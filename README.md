# PaySplit API

- **Live Deployed API:** https://paysplit-api-613w.onrender.com
- **Interactive Swagger Docs:** https://paysplit-api-613w.onrender.com/docs
- **OpenAPI Spec:** https://paysplit-api-613w.onrender.com/openapi.json

**Automated Salary Routing, Savings Allocation & Beneficiary Disbursement Engine**

PaySplit is a fintech backend API that automatically routes a user's incoming salary into multiple destinations—personal savings vaults and transfers to external beneficiaries—based on user-defined rules executed automatically on every salary pay-in or scheduled pay cycle.

---

## 1. Architecture & Approach Overview

- **Integer Minor-Unit Accounting (Kobo):** All balances, split rules, and ledger entries are stored and calculated in integer kobo (`₦1.00 = 100 kobo`) with basis-point percentages (`20% = 2000 bps`), eliminating floating-point rounding discrepancies.
- **Idempotency & Replay Safety:**
  - `SplitRun.income_transaction_id` prevents any salary deposit or scheduled pay cycle from ever splitting twice.
  - `WebhookEvent.reference` deduplicates Paystack webhook retries, and `x-paystack-signature` (HMAC-SHA512) verifies payload authenticity.
- **Tiered KYC Gate:** Users start at **Tier 0 (Unverified)** upon registration and unlock **Tier 1 (Verified)** after passing Nigerian NIN/BVN + liveness verification. Sensitive ID numbers are masked and hashed (`SHA-256`) before persistence.
- **Automated + Manual Execution:** Splits execute automatically when a salary deposit hits the user's dedicated collection account (`POST /api/v1/webhooks/paystack`), on a 24-hour background scheduler (`APScheduler`), or via manual trigger (`POST /api/v1/splits/manual`).

---

## 2. Tool-Choice Writeup (Required)

| Layer | Choice | Why It Was Selected |
| :--- | :--- | :--- |
| **Language & Web Framework** | **Python 3.12 + FastAPI** | Provides asynchronous request handling (`async/await`) for external sandbox APIs, automatic Pydantic request validation, and built-in **OpenAPI 3.1 (`/openapi.json`) + Swagger UI (`/docs`)** documentation out of the box. |
| **Database & ORM** | **SQLAlchemy 2.0 + SQLite / PostgreSQL** | Enables atomic database transactions (`flush` / `commit` / `rollback`) so wallet credits, split runs, and ledger records succeed or fail together without partial state corruption. SQLite is used for zero-friction local testing while PostgreSQL is supported via `DATABASE_URL` in production. |
| **Authentication & Security** | **JWT (`python-jose`) + `bcrypt` (`passlib`)** | Stateless Bearer token authentication protects all user-scoped endpoints (`/wallets`, `/beneficiaries`, `/split-rules`, `/transactions`), while `bcrypt` secures user passwords and `SHA-256` protects KYC identifiers. |
| **Payments Sandbox** | **Paystack API (Test Mode)** | Supports Nigerian customer creation (`POST /customer`), dedicated collection accounts (with deterministic sandbox virtual NUBAN fallback when live NUBAN activation is restricted on unverified starter accounts), transfer recipient setup (`POST /transferrecipient`), payouts (`POST /transfer`), and signed webhooks. |
| **KYC Verification Sandbox** | **Dojah / Paystack Nigerian KYC Adapter** | Validates 11-digit Nigerian **NIN** and **BVN** inputs alongside liveness checks against live sandbox credentials before unlocking Tier 1 disbursements. |
| **Background Scheduling** | **APScheduler** | Lightweight in-process scheduler (`BackgroundScheduler`) running periodic pay-cycle checks with deterministic cycle keys (`AUTO-CYCLE-{user_id}-{YYYY-MM}`) to prevent duplicate monthly runs. |
| **Free Hosting Platform** | **Render (Free Web Service)** | Auto-deploys directly from GitHub with HTTPS enabled, custom environment variables, and zero cost. |

---

## 3. Local Setup & Running Instructions

```bash
# 1. Clone the repository
git clone https://github.com
cd paysplit.api

# 2. Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment variables
cp .env.example .env
# Edit .env and add your PAYSTACK_SECRET_KEY (sk_test_...)

# 5. Start the API server
uvicorn main:app --reload
```

- **Swagger UI (Interactive Docs):** `http://localhost:8000/docs`
- **OpenAPI Spec JSON:** `http://localhost:8000/openapi.json` (also exported in `openapi.json`)

---

## 4. Exercising the API (`curl` End-to-End Flow)

```bash
# 1. Register a user
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com","full_name":"Ummulkusum Musa","password":"StrongPass123!"}'

# 2. Login and capture JWT token
TOKEN=\$(curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com","password":"StrongPass123!"}' | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

# 3. Verify Nigerian KYC (NIN)
curl -X POST http://localhost:8000/api/v1/kyc/verify \
  -H "Authorization: Bearer \$TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"kyc_type":"NIN","kyc_value":"12345678901"}'

# 4. Provision Dedicated Salary Collection Account
curl -X GET http://localhost:8000/api/v1/income/account \
  -H "Authorization: Bearer \$TOKEN"

# 5. Create Savings Wallet & Beneficiary
curl -X POST http://localhost:8000/api/v1/wallets \
  -H "Authorization: Bearer \$TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"Emergency Savings","wallet_type":"savings"}'

curl -X POST http://localhost:8000/api/v1/beneficiaries \
  -H "Authorization: Bearer \$TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"full_name":"Mother","bank_name":"GTBank","account_number":"0123456789"}'

# 6. Create Split Rules (20% = 2000 bps to Wallet 1; NGN 100,000 = 10000000 kobo to Beneficiary 1)
curl -X POST http://localhost:8000/api/v1/split-rules \
  -H "Authorization: Bearer \$TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"Save 20%","split_type":"percentage","amount":2000,"destination_type":"wallet","destination_id":1}'

curl -X POST http://localhost:8000/api/v1/split-rules \
  -H "Authorization: Bearer \$TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"Send Mother 100k","split_type":"fixed","amount":10000000,"destination_type":"beneficiary","destination_id":1}'

# 7. Trigger a Manual Split or Simulate Paystack Webhook
curl -X POST http://localhost:8000/api/v1/splits/manual \
  -H "Authorization: Bearer \$TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"amount":60000000}'

# 8. View Transaction History & Audit Trail
curl -X GET http://localhost:8000/api/v1/transactions \
  -H "Authorization: Bearer \$TOKEN"
```

*(You can also run the automated end-to-end test script via `python3 test_e2e.py`.)*
