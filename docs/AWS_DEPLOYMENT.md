# AWS Deployment Guide

> **Status:** this guide and the configuration it uses (Dockerfiles, `docker-compose.yml`, S3 storage settings) are prepared, but **no AWS deployment has been performed** as part of this project build. Follow the steps below in your own AWS account; costs apply beyond the free tier.

## Target architecture
```
Internet ──▶ (optional) Route 53 + ACM certificate ──▶ Application Load Balancer :443
                                                          │
                                       EC2 (Docker): backend :8000 + ai_service :8001 (private)
                                                          │                       │
                                              RDS for MySQL (private subnet)   S3 bucket (resumes, private)
```

## 1. IAM basics
1. Never use the root account for daily work: enable MFA on root, create an **IAM Identity Center** or IAM admin user for yourself.
2. Create an **IAM role for EC2** (`resume-app-ec2-role`) with a least-privilege inline policy for the resume bucket only:
```json
{ "Version": "2012-10-17", "Statement": [
  { "Effect": "Allow", "Action": ["s3:PutObject", "s3:GetObject", "s3:DeleteObject"],
    "Resource": "arn:aws:s3:::YOUR-RESUME-BUCKET/resumes/*" },
  { "Effect": "Allow", "Action": ["s3:ListBucket"], "Resource": "arn:aws:s3:::YOUR-RESUME-BUCKET" } ] }
```
   Add the managed policy `AmazonSSMManagedInstanceCore` so you can connect with Session Manager instead of opening SSH.
3. Because the instance has a role, **no AWS access keys go into `.env`** — boto3/django-storages pick up temporary credentials automatically.

## 2. Networking (VPC)
* Use a VPC with public subnets (ALB, or EC2 if no ALB) and private subnets (RDS).
* Security groups:
  * `sg-alb`: inbound 443 (and 80 → redirect) from 0.0.0.0/0.
  * `sg-app` (EC2): inbound 8000 **only from `sg-alb`**; no public 8001; SSH closed (use SSM).
  * `sg-db` (RDS): inbound 3306 **only from `sg-app`**.

## 3. S3 for resume storage
1. Create bucket `YOUR-RESUME-BUCKET` in your region (e.g. `ap-south-1`), **Block all public access = ON**, default encryption SSE-S3 (or SSE-KMS), versioning optional.
2. Optional lifecycle rule to expire old resume versions.
3. App settings in `.env`: `USE_S3=true`, `AWS_STORAGE_BUCKET_NAME=YOUR-RESUME-BUCKET`, `AWS_S3_REGION_NAME=ap-south-1`. Files are stored privately; downloads use time-limited presigned URLs (`querystring_auth=True`).

## 4. RDS for MySQL
1. RDS → Create database → MySQL 8.4, template Free tier / Dev-Test, instance `db.t4g.micro`.
2. Identifier `resume-screening-db`; master user `admin` with a generated password stored in **AWS Secrets Manager**.
3. Connectivity: private subnets, **Public access = No**, security group `sg-db`. Enable automated backups and storage encryption.
4. From the EC2 host create the app database and least-privilege user (replace the password):
```sql
CREATE DATABASE resume_screening CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'resume_app'@'%' IDENTIFIED BY '<strong-password>';
GRANT ALL PRIVILEGES ON resume_screening.* TO 'resume_app'@'%';
```
5. `.env`: `MYSQL_HOST=<rds-endpoint>`, `MYSQL_USER=resume_app`, `MYSQL_PASSWORD=<strong-password>`.

## 5. EC2
1. Launch Ubuntu 24.04 LTS, `t3.large` (TensorFlow + PyTorch need ≈ 3–4 GB RAM), 30 GB gp3, subnet public (or private behind ALB/NAT), security group `sg-app`, IAM role `resume-app-ec2-role`.
2. Connect via Session Manager, then install Docker:
```bash
sudo apt-get update && sudo apt-get install -y ca-certificates curl git
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker ubuntu && newgrp docker
```
3. Deploy:
```bash
git clone https://github.com/<you>/resume-screening-system.git && cd resume-screening-system
cp .env.example .env && nano .env      # production values, DJANGO_DEBUG=false, DJANGO_ALLOWED_HOSTS=<domain>,
                                       # DJANGO_CSRF_TRUSTED_ORIGINS=https://<domain>, CORS_ALLOWED_ORIGINS=https://<domain>
```
4. With RDS, the compose `mysql` service is not needed. Create `docker-compose.prod.yml`:
```yaml
services:
  backend:
    depends_on: !override
      ai_service:
        condition: service_healthy
    environment:
      MYSQL_HOST: ${MYSQL_HOST}
      SECURE_COOKIES: "true"
      SEED_ON_START: "false"
```
   Start only the two application services (the local `mysql` container is not started):
```bash
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build backend ai_service
docker compose logs -f backend
```
5. Create an admin: `docker compose exec backend python manage.py createsuperuser`.

## 6. HTTPS & load balancer
Request a certificate in **ACM** for your domain, create an **Application Load Balancer** (HTTPS 443 → target group EC2:8000, health check `/api/health/`), redirect 80 → 443, and point a Route 53 alias record to the ALB.

## 7. Environment variables (production)
| Variable | Value |
|---|---|
| `DJANGO_SECRET_KEY`, `JWT_SIGNING_KEY`, `AI_SERVICE_API_KEY` | long random values (Secrets Manager / SSM Parameter Store) |
| `DJANGO_DEBUG` | `false` |
| `DJANGO_ALLOWED_HOSTS` | your domain |
| `DB_ENGINE` / `MYSQL_*` | `mysql` / RDS endpoint & app user |
| `USE_S3`, `AWS_STORAGE_BUCKET_NAME`, `AWS_S3_REGION_NAME` | S3 settings |
| `AI_SERVICE_MODE` | `http` |

Optionally load secrets at boot: `aws ssm get-parameters-by-path --path /resume-app/ --with-decryption` → write `.env` with `chmod 600`.

## 8. Security checklist
- [ ] No secrets in git; `.env` permission 600; rotate keys periodically.
- [ ] RDS and the AI service are not publicly reachable; only the ALB is.
- [ ] HTTPS everywhere, `SECURE_COOKIES=true`, HSTS on the ALB/proxy.
- [ ] S3 Block Public Access on, encryption on, least-privilege IAM role.
- [ ] Automated RDS backups + snapshot before migrations.
- [ ] CloudWatch alarms (CPU, 5xx, RDS storage); container logs via CloudWatch agent.
- [ ] OS patching (`unattended-upgrades`), Docker images rebuilt regularly.
- [ ] Resumes contain personal data: define retention, restrict access, comply with applicable privacy law.

## 9. Updating
```bash
git pull && docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build backend ai_service
```
Migrations run automatically in the backend entrypoint.
