import hashlib, hmac, json, time, httpx, config

BASE = "http://localhost" + ":8000/api/v1"
email = f"demo_{int(time.time())}@example.com"
pw = "StrongPass123!"

with httpx.Client(timeout=20.0) as c:
    r = c.post(f"{BASE}/auth/register", json={"email": email, "full_name": "Ummulkusum Musa", "password": pw})
    assert r.status_code in (200, 201), r.text
    token = c.post(f"{BASE}/auth/login", json={"email": email, "password": pw}).json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}

    kyc = c.post(f"{BASE}/kyc/verify", headers=h, json={"kyc_type": "NIN", "kyc_value": "12345678901"})
    print("1. KYC:", kyc.status_code, kyc.json())

    inc_data = c.get(f"{BASE}/income/account", headers=h).json()
    print("2. Income Account:", inc_data)

    w = c.post(f"{BASE}/wallets", headers=h, json={"name": "Emergency Savings", "wallet_type": "savings"}).json()
    b = c.post(f"{BASE}/beneficiaries", headers=h, json={"full_name": "Mother", "bank_name": "GTBank", "account_number": "0123456789"}).json()
    print("3. Wallet & Beneficiary IDs:", w["id"], b["id"])

    c.post(f"{BASE}/split-rules", headers=h, json={"name": "Save 20%", "split_type": "percentage", "amount": 2000, "destination_type": "wallet", "destination_id": w["id"]})
    c.post(f"{BASE}/split-rules", headers=h, json={"name": "Send Mother 100k", "split_type": "fixed", "amount": 10000000, "destination_type": "beneficiary", "destination_id": b["id"]})

    payload = json.dumps({
        "event": "charge.success",
        "data": {
            "reference": f"SALARY-{int(time.time())}",
            "amount": 60000000,
            "account_number": inc_data["dedicated_account_number"],
        },
    }).encode()
    secret = getattr(config, "PAYSTACK_WEBHOOK_SECRET", "") or config.PAYSTACK_SECRET_KEY
    sig = hmac.new(secret.encode(), payload, hashlib.sha512).hexdigest()
    wh = c.post(f"{BASE}/webhooks/paystack", content=payload, headers={"x-paystack-signature": sig, "Content-Type": "application/json"})
    print("4. Webhook Auto-Split:", wh.status_code, wh.json())

    tx_resp = c.get(f"{BASE}/transactions", headers=h).json()
    txs = tx_resp if isinstance(tx_resp, list) else tx_resp.get("transactions", tx_resp.get("items", []))
    print("5. Transactions Recorded:", len(txs), [(t["transaction_type"], t["amount"], t["description"]) for t in txs])
