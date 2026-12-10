from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from database import get_db
from models import User, Transaction
from schemas import ManualSplitRequest, SplitRunResponse, AllocationResponse
from auth import get_current_user
from services.split_engine import execute_split

router = APIRouter(prefix="/api/v1/splits", tags=["Splits"])


@router.post("/manual", response_model=SplitRunResponse)
def manual_split(
    data: ManualSplitRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.kyc_status != "verified":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="KYC verification is required before splitting funds",
        )

    if data.amount <= 0:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="amount must be greater than zero",
        )

    try:
        run = execute_split(
            db=db,
            user_id=current_user.id,
            total_amount=data.amount,
            trigger_type="manual",
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        )

    transactions = db.query(Transaction).filter(
        Transaction.split_run_id == run.id
    ).order_by(Transaction.id).all()

    allocations = [
        AllocationResponse(
            rule_id=transaction.id,
            name=transaction.description,
            destination_type=transaction.transaction_type,
            destination_id=(
                transaction.destination_wallet_id
                or transaction.destination_beneficiary_id
            ),
            amount=transaction.amount,
        )
        for transaction in transactions
    ]

    return {
        "id": run.id,
        "total_amount": run.total_amount,
        "status": run.status,
        "trigger_type": run.trigger_type,
        "allocations": allocations,
        "remainder": run.total_amount - sum(a.amount for a in allocations),
    }
