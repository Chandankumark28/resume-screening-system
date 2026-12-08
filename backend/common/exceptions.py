"""Consistent JSON error envelope for every API error."""
import logging

from rest_framework.views import exception_handler

from common.ai_client import AIServiceError

logger = logging.getLogger(__name__)


def api_exception_handler(exc, context):
    if isinstance(exc, AIServiceError):
        from rest_framework.response import Response

        logger.warning("AI service error: %s", exc)
        return Response({"error": "ai_service_error", "detail": exc.detail}, status=exc.status_code)
    response = exception_handler(exc, context)
    if response is not None and isinstance(response.data, dict) and "detail" in response.data and len(response.data) == 1:
        response.data = {"error": getattr(exc, "default_code", "error"), "detail": response.data["detail"]}
    return response
