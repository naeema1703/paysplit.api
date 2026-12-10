from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from database import get_db
from models import User, Wallet, Transaction
from schemas import TransactionResponse, TransactionListResponse, WalletBalanceResponse
from auth import get_current_user

router = APIRouter(prefix="/api/v1", tags=["Transactions"])


@router.get("/transactions", response_model=TransactionListResponse)
def list_transactions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    transactions = (
        db.query(Transaction)
        .filter(Transaction.user_id == current_user.id)
        .order_by(Transaction.created_at.desc(), Transaction.id.desc())
        .all()
    )
    return {
        "items": transactions,
        "count": len(transactions),
    }


@router.get("/transactions/{transaction_id}", response_model=TransactionResponse)
def get_transaction(
    transaction_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    transaction = (
        db.query(Transaction)
        .filter(
            Transaction.id == transaction_id,
            Transaction.user_id == current_user.id,
        )
        .first()
    )
    if not transaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found",
        )
    return transaction


@router.get("/wallets/{wallet_id}/statement", response_model=list[TransactionResponse])
def wallet_statement(
    wallet_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    wallet = (
        db.query(Wallet)
        .filter(
            Wallet.id == wallet_id,
            Wallet.user_id == current_user.id,
        )
        .first()
    )
    if not wallet:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Wallet not found",
        )

    return (
        db.query(Transaction)
        .filter(
            Transaction.user_id == current_user.id,
            Transaction.destination_wallet_id == wallet_id,
        )
        .order_by(Transaction.created_at.desc(), Transaction.id.desc())
        .all()
    )


@router.get("/wallets/{wallet_id}/balance", response_model=WalletBalanceResponse)
def wallet_balance(
    wallet_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    wallet = (
        db.query(Wallet)
        .filter(
            Wallet.id == wallet_id,
            Wallet.user_id == current_user.id,
        )
        .first()
    )
    if not wallet:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Wallet not found",
        )

    return {
        "wallet_id": wallet.id,
        "wallet_name": wallet.name,
        "balance": wallet.balance,
        "currency": "NGN",
    }