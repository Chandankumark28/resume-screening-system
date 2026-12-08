from authentication.models import User

from .base import TEST_PASSWORD, BaseAPITest


class RegistrationTests(BaseAPITest):
    def test_candidate_registration_returns_tokens_and_creates_profile(self):
        res = self.client.post("/api/auth/register/", {"email": "New@Test.local", "password": TEST_PASSWORD,
                                                       "role": "candidate", "full_name": "New Person"}, format="json")
        self.assertEqual(res.status_code, 201, res.content)
        self.assertIn("access", res.data)
        self.assertEqual(res.data["user"]["role"], "candidate")
        user = User.objects.get(email="new@test.local")  # email normalised to lower case
        self.assertTrue(hasattr(user, "candidate_profile"))

    def test_recruiter_requires_company(self):
        res = self.client.post("/api/auth/register/", {"email": "r@test.local", "password": TEST_PASSWORD,
                                                       "role": "recruiter", "full_name": "R"}, format="json")
        self.assertEqual(res.status_code, 400)
        self.assertIn("company_name", res.data)

    def test_cannot_self_register_as_admin(self):
        res = self.client.post("/api/auth/register/", {"email": "a@test.local", "password": TEST_PASSWORD,
                                                       "role": "admin", "full_name": "A"}, format="json")
        self.assertEqual(res.status_code, 400)

    def test_duplicate_email_rejected(self):
        self.make_candidate(email="dup@test.local")
        res = self.client.post("/api/auth/register/", {"email": "DUP@test.local", "password": TEST_PASSWORD,
                                                       "role": "candidate", "full_name": "Dup"}, format="json")
        self.assertEqual(res.status_code, 400)

    def test_weak_password_rejected(self):
        res = self.client.post("/api/auth/register/", {"email": "w@test.local", "password": "12345678",
                                                       "role": "candidate", "full_name": "W"}, format="json")
        self.assertEqual(res.status_code, 400)


class LoginTests(BaseAPITest):
    def test_login_and_me(self):
        user = self.make_candidate()
        data = self.login(user)
        self.assertEqual(data["user"]["email"], user.email)
        me = self.client.get("/api/auth/me/")
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.data["role"], "candidate")

    def test_wrong_password(self):
        user = self.make_candidate()
        res = self.client.post("/api/auth/login/", {"email": user.email, "password": "wrong-password"}, format="json")
        self.assertEqual(res.status_code, 401)

    def test_protected_endpoint_requires_token(self):
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 401)
        self.client.credentials(HTTP_AUTHORIZATION="Bearer not-a-real-token")
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 401)

    def test_refresh_and_logout_blacklists_token(self):
        data = self.login(self.make_candidate())
        refreshed = self.client.post("/api/auth/refresh/", {"refresh": data["refresh"]}, format="json")
        self.assertEqual(refreshed.status_code, 200)
        new_refresh = refreshed.data["refresh"]
        self.assertEqual(self.client.post("/api/auth/logout/", {"refresh": new_refresh}, format="json").status_code, 205)
        again = self.client.post("/api/auth/refresh/", {"refresh": new_refresh}, format="json")
        self.assertEqual(again.status_code, 401)

    def test_role_permissions(self):
        self.login(self.make_candidate())
        self.assertEqual(self.client.get("/api/recruiters/me/dashboard/").status_code, 403)
        self.assertEqual(self.client.get("/api/candidates/search/").status_code, 403)
