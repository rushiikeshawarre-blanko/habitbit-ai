# Backlog: Sprint 5 Security Hardening Plan

This document outlines the security preparation tasks for Sprint 5. No implementation is performed in Sprint 2.

## 🔒 1. Enable Row Level Security (RLS)
To protect data integrity, Row Level Security (RLS) must be enabled on the `users` table (and all future tables like `orders` or `receipts`). This prevents unauthorized queries from bypass security rules.
* **Action Item:** Run `ALTER TABLE users ENABLE ROW LEVEL SECURITY;`.
* **Action Item:** Define SELECT/INSERT/UPDATE policies that restrict access to the authenticated owner (`auth.uid()`).

## 🚫 2. Restrict Direct Table Access
Access to backend Postgres tables through the Supabase PostgREST client must be strictly restricted.
* **Action Item:** Ensure that direct write permissions to public tables are limited to verified backend functions or authenticated app workflows.
* **Action Item:** Revoke public access where not needed, utilizing standard API policies.

## 🔑 3. Secure Gmail Refresh Token Storage
In Sprint 3, HabitBite will ingest Swiggy/Zomato emails via the Gmail API, which returns long-lived OAuth refresh tokens. These tokens are highly sensitive credentials and must be stored securely.
* **Action Item:** Encrypt Gmail refresh tokens at rest in the database (e.g., using pgSodium encryption in Supabase or an application-level AES-256 cipher).
* **Action Item:** Limit database decryption key permissions strictly to the backend ingestion runner service.

## 🔄 4. Secret Rotation and Access Management
Implement automated rotation and validation policies for API keys and authorization variables.
* **Action Item:** Set up a key rotation cycle for `GOOGLE_CLIENT_SECRET`, `NEXTAUTH_SECRET`, and Supabase service keys.
* **Action Item:** Integrate credential storage with a secure key manager (like Doppler, Google Secret Manager, or HashiCorp Vault) rather than static `.env` text files in production.

## 📝 5. Audit Logging and Observability
Log security-relevant events for debugging, performance tracking, and anomaly detection.
* **Action Item:** Set up audit triggers inside PostgreSQL to track row modifications.
* **Action Item:** Configure centralized logging in the backend server for failed login attempts, database schema queries, or credential validation issues.

## 🛡️ 6. Production Security Review
Conduct a pre-release security validation audit.
* **Action Item:** Perform vulnerability scans on npm dependencies.
* **Action Item:** Audit API CORS configurations to ensure only authorized frontend origins can query backend microservices.
