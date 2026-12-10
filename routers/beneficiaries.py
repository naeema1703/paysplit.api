from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from database import get_db
from models import User, Beneficiary
from schemas import BeneficiaryCreate, BeneficiaryUpdate, BeneficiaryResponse
from auth import get_current_user

router = APIRouter(prefix="/api/v1/beneficiaries", tags=["Beneficiaries"])


@router.get("", response_model=list[BeneficiaryResponse])
def list_beneficiaries(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(Beneficiary)
        .filter(Beneficiary.user_id == current_user.id)
        .order_by(Beneficiary.id)
        .all()
    )


@router.post("", response_model=BeneficiaryResponse, status_code=status.HTTP_201_CREATED)
def create_beneficiary(
    data: BeneficiaryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    account_number = data.account_number.strip()
    if not account_number.isdigit() or not (10 <= len(account_number) <= 11):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="account_number must contain 10 or 11 digits",
        )

    beneficiary = Beneficiary(
        user_id=current_user.id,
        full_name=data.full_name.strip(),
        bank_name=data.bank_name.strip(),
        account_number=account_number,
    )
    db.add(beneficiary)
    db.commit()
    db.refresh(beneficiary)
    return beneficiary


@router.get("/{beneficiary_id}", response_model=BeneficiaryResponse)
def get_beneficiary(
    beneficiary_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    beneficiary = (
        db.query(Beneficiary)
        .filter(
            Beneficiary.id == beneficiary_id,
            Beneficiary.user_id == current_user.id,
        )
        .first()
    )
    if not beneficiary:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Beneficiary not found",
        )
    return beneficiary


@router.patch("/{beneficiary_id}", response_model=BeneficiaryResponse)
def update_beneficiary(
    beneficiary_id: int,
    data: BeneficiaryUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    beneficiary = (
        db.query(Beneficiary)
        .filter(
            Beneficiary.id == beneficiary_id,
            Beneficiary.user_id == current_user.id,
        )
        .first()
    )
    if not beneficiary:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Beneficiary not found",
        )

    changes = data.model_dump(exclude_unset=True)
    if "account_number" in changes:
        account_number = changes["account_number"].strip()
        if not account_number.isdigit() or not (10 <= len(account_number) <= 11):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="account_number must contain 10 or 11 digits",
            )
        changes["account_number"] = account_number

    for field, value in changes.items():
        setattr(beneficiary, field, value)

    db.commit()
    db.refresh(beneficiary)
    return beneficiary


@router.delete("/{beneficiary_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_beneficiary(
    beneficiary_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    beneficiary = (
        db.query(Beneficiary)
        .filter(
            Beneficiary.id == beneficiary_id,
            Beneficiary.user_id == current_user.id,
        )
        .first()
    )
    if not beneficiary:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Beneficiary not found",
        )

    db.delete(beneficiary)
    db.commit()