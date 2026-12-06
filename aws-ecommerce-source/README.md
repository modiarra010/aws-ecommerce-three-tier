# AWS three-tier e-commerce PoC

Learning application for a public Nginx EC2 web tier, private Flask/Gunicorn EC2 app tier, and private RDS MySQL 8.4. Demo orders only; use fictitious customer data. Not production-ready.

## Deployment outline
1. Upload source to GitHub; clone on both servers over HTTPS. Never commit credentials.
2. Initialize `database/schema.sql` using the MySQL administrator via a verified TLS connection from the app server. Do not grant schema creation to the runtime user.
3. On backend, create Python 3.12 venv, install `backend/requirements.txt`, download AWS RDS CA bundle. Configure environment variables `DB_SECRET_ARN` (restricted application secret full ARN), `RDS_CA_BUNDLE` (absolute CA bundle path), `FLASK_SECRET_KEY` (strong random value, keep outside repo), `AWS_REGION=us-east-1`. Use EC2 role credentials, not static keys. Start Gunicorn bound to 0.0.0.0:5000 under a non-root service account. Configure systemd for persistence.
4. On web server, serve `frontend/` with Nginx and proxy `/api/` to the private backend IP port 5000. Use valid HTTPS on Nginx before testing login (secure cookies require HTTPS). See `scripts/nginx.conf.example` for a template, not a drop-in configuration.
5. Test health, sign-up, login, cart, demo order and history. Use only dummy data. Internal web-to-app hop is HTTP in this initial lab; enable internal TLS before real data. Add rate limiting, secret rotation-aware caching, production observability and deployment automation before production use.

## Security design
Application role retrieves only its own Secrets Manager secret. MySQL user has SELECT, INSERT and UPDATE on ecommerce, not DDL privileges. Boto3 uses the EC2 role; PyMySQL verifies the RDS certificate and hostname. Passwords are salted hashes using Werkzeug. Parameterized SQL, CSRF tokens and per-user order filtering are included. Secrets are cached for the process lifetime; restart workers after rotation in this PoC. No real payment processing. Order history displays one row per product purchased, not grouped transactions.

See `documentation/README.md` for the evidence checklist. Source supplied as a starter application; live AWS integration must be tested during deployment.
