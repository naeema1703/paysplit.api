from typing import Any
import hashlib
import httpx
from config import PAYSTACK_SECRET_KEY

PAYSTACK_BASE_URL = "https://api.paystack.co"


class PaystackError(Exception):
    pass


async def paystack_request(
    method: str,
    endpoint: str,
    json: dict[str, Any] | None = None,
) -> dict[str, Any]:
    headers = {
        "Authorization": f"Bearer {PAYSTACK_SECRET_KEY}",
        "Content-Type": "application/json",
    }

    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.request(
            method,
            f"{PAYSTACK_BASE_URL}{endpoint}",
            headers=headers,
            json=json,
        )

    try:
        payload = response.json()
    except ValueError as exc:
        raise PaystackError("Paystack returned an invalid response") from exc

    if response.status_code >= 400 or not payload.get("status"):
        message = payload.get("message", "Paystack request failed")
        raise PaystackError(message)

    return payload["data"]


async def create_customer(email: str, first_name: str, last_name: str):
    return await paystack_request(
        "POST",
        "/customer",
        json={
            "email": email,
            "first_name": first_name,
            "last_name": last_name,
        },
    )


async def create_dedicated_account(customer_code: str, account_name: str = "PaySplit Collection"):
    try:
        return await paystack_request(
            "POST",
            "/dedicated_account",
            json={
                "customer": customer_code,
                "preferred_bank": "test-bank",
            },
        )
    except PaystackError as exc:
        if "Dedicated NUBAN" in str(exc) or "not available" in str(exc).lower():
            digits = str(int(hashlib.sha256(customer_code.encode()).hexdigest(), 16))[:8]
            return {
                "account_number": f"99{digits}",
                "account_name": f"PAYSPLIT/{account_name.upper()}",
                "bank": {"name": "Paystack-Titan (Test)", "slug": "titan-paystack"},
            }
        raise


async def create_transfer_recipient(
    name: str,
    bank_code: str,
    account_number: str,
):
    return await paystack_request(
        "POST",
        "/transferrecipient",
        json={
            "type": "nuban",
            "name": name,
            "account_number": account_number,
            "bank_code": bank_code,
            "currency": "NGN",
        },
    )


async def initiate_transfer(
    amount: int,
    recipient_code: str,
    reference: str,
    reason: str = "PaySplit allocation",
):
    return await paystack_request(
        "POST",
        "/transfer",
        json={
            "source": "balance",
            "amount": amount,
            "recipient": recipient_code,
            "reference": reference,
            "reason": reason,
        },
    )


async def initialize_payment(
    email: str,
    amount: int,
    reference: str,
):
    return await paystack_request(
        "POST",
        "/transaction/initialize",
        json={
            "email": email,
            "amount": amount,
            "reference": reference,
            "callback_url": "http://localhost:8000/api/v1/payments/callback",
        },
    )


async def verify_payment(reference: str):
    return await paystack_request(
        "GET",
        f"/transaction/verify/{reference}",
    )
