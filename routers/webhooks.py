import hashlib
import hmac
import json

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy.orm import Session

from config import PAYSTACK_WEBHOOK_SECRET
from database import get_db
from models import IncomeSource, Transaction, User, Wallet, WebhookEvent
from services.split_engine import execute_split

router = APIRouter(prefix="/api/v1/webhooks", tags=["Webhooks"])


def verify_paystack_signature(
    raw_body: bytes,
    signature: str | None,
) -> None:
    if not PAYSTACK_WEBHOOK_SECRET:
        return

    if not signature:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Paystack signature",
        )

    expected = hmac.new(
        PAYSTACK_WEBHOOK_SECRET.encode("utf-8"),
        raw_body,
        hashlib.sha512,
    ).hexdigest()

    if not hmac.compare_digest(expected, signature):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Paystack signature",
        )


@router.post("/paystack")
async def paystack_webhook(
    request: Request,
    x_paystack_signature: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    raw_body = await request.body()
    verify_paystack_signature(raw_body, x_paystack_signature)

    try:
        payload = json.loads(raw_body)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid JSON payload",
        ) from exc

    event = payload.get("event")
    data = payload.get("data", {})
    reference = data.get("reference")

    if not event or not reference:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Event and reference are required",
        )

    existing = (
        db.query(WebhookEvent)
        .filter(WebhookEvent.reference == reference)
        .first()
    )
    if existing:
        return {"status": "ok", "message": "Duplicate event ignored"}

    webhook_event = WebhookEvent(
        event_type=event,
        reference=reference,
        payload=json.dumps(payload),
        processed=False,
    )
    db.add(webhook_event)
    db.commit()

    if event == "charge.success":
        income_source = (
            db.query(IncomeSource)
            .filter(
                IncomeSource.dedicated_account_number
                == str(data.get("account_number"))
            )
            .first()
        )

        if not income_source:
            webhook_event.processed = False
            db.commit()
            return {
                "status": "ignored",
                "message": "No collection account matches this payment",
            }

        user = db.query(User).filter(User.id == income_source.user_id).first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Income owner not found",
            )

        amount = int(data.get("amount", 0))
        if amount <= 0:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Payment amount must be greater than zero",
            )

        income_transaction = Transaction(
            user_id=user.id,
            transaction_type="income",
            amount=amount,
            status="completed",
            reference=reference,
            description="Salary received via Paystack dedicated account",
            provider_reference=str(data.get("id", "")),
        )
        db.add(income_transaction)

        general_wallet = (
            db.query(Wallet)
            .filter(
                Wallet.user_id == user.id,
                Wallet.wallet_type == "general",
            )
            .first()
        )
        if not general_wallet:
            general_wallet = Wallet(
                user_id=user.id,
                name="Main Wallet",
                wallet_type="general",
            )
            db.add(general_wallet)
            db.flush()

        general_wallet.balance += amount
        db.flush()

        execute_split(
            db=db,
            user_id=user.id,
            total_amount=amount,
            trigger_type="automatic",
            income_transaction_id=reference,
        )

        webhook_event.processed = True
        db.commit()

        return {
            "status": "ok",
            "message": "Salary received and split executed",
        }

    webhook_event.processed = True
    db.commit()
    return {"status": "ok", "message": "Webhook received"}