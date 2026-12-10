from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from database import get_db
from models import User, IncomeSource
from schemas import IncomeSourceResponse
from auth import get_current_user
from services.paystack import (
    PaystackError,
    create_customer,
    create_dedicated_account,
)

router = APIRouter(prefix="/api/v1/income", tags=["Income"])


@router.get("/account", response_model=IncomeSourceResponse)
async def get_income_account(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = (
        db.query(IncomeSource)
        .filter(IncomeSource.user_id == current_user.id)
        .first()
    )

    if existing:
        return existing

    name_parts = current_user.full_name.strip().split()
    first_name = name_parts[0]
    last_name = name_parts[-1] if len(name_parts) > 1 else first_name

    try:
        customer = await create_customer(
            email=current_user.email,
            first_name=first_name,
            last_name=last_name,
        )
        account = await create_dedicated_account(customer["customer_code"])
    except PaystackError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Paystack error: {exc}",
        )

    income_source = IncomeSource(
        user_id=current_user.id,
        paystack_customer_code=customer["customer_code"],
        dedicated_account_number=account["account_number"],
        dedicated_account_bank=account["bank"]["name"],
        dedicated_account_name=account["account_name"],
    )
    db.add(income_source)
    db.commit()
    db.refresh(income_source)
    return income_source