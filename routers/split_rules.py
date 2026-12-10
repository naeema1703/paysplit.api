from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from database import get_db
from models import User, Wallet, Beneficiary, SplitRule
from schemas import SplitRuleCreate, SplitRuleUpdate, SplitRuleResponse
from auth import get_current_user

router = APIRouter(prefix="/api/v1/split-rules", tags=["Split Rules"])


def get_owned_destination(db, destination_type, destination_id, user_id):
    if destination_type == "wallet":
        destination = (
            db.query(Wallet)
            .filter(Wallet.id == destination_id, Wallet.user_id == user_id)
            .first()
        )
    elif destination_type == "beneficiary":
        destination = (
            db.query(Beneficiary)
            .filter(
                Beneficiary.id == destination_id,
                Beneficiary.user_id == user_id,
            )
            .first()
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="destination_type must be 'wallet' or 'beneficiary'",
        )

    if not destination:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Destination not found",
        )

    return destination


def validate_rule(data, db, user_id):
    if data.split_type not in {"percentage", "fixed"}:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="split_type must be 'percentage' or 'fixed'",
        )

    if data.split_type == "percentage":
        if data.amount < 1 or data.amount > 10000:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="percentage must be between 1 and 10000 basis points",
            )
    elif data.amount < 1:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="fixed amount must be greater than zero",
        )

    get_owned_destination(
        db,
        data.destination_type,
        data.destination_id,
        user_id,
    )


@router.get("", response_model=list[SplitRuleResponse])
def list_split_rules(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(SplitRule)
        .filter(SplitRule.user_id == current_user.id)
        .order_by(SplitRule.order, SplitRule.id)
        .all()
    )


@router.post("", response_model=SplitRuleResponse, status_code=status.HTTP_201_CREATED)
def create_split_rule(
    data: SplitRuleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    validate_rule(data, db, current_user.id)

    rule = SplitRule(
        user_id=current_user.id,
        name=data.name.strip(),
        split_type=data.split_type,
        amount=data.amount,
        destination_type=data.destination_type,
        destination_id=data.destination_id,
    )
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule


@router.get("/{rule_id}", response_model=SplitRuleResponse)
def get_split_rule(
    rule_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rule = (
        db.query(SplitRule)
        .filter(SplitRule.id == rule_id, SplitRule.user_id == current_user.id)
        .first()
    )
    if not rule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Split rule not found",
        )
    return rule


@router.patch("/{rule_id}", response_model=SplitRuleResponse)
def update_split_rule(
    rule_id: int,
    data: SplitRuleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rule = (
        db.query(SplitRule)
        .filter(SplitRule.id == rule_id, SplitRule.user_id == current_user.id)
        .first()
    )
    if not rule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Split rule not found",
        )

    changes = data.model_dump(exclude_unset=True)

    if "amount" in changes:
        if rule.split_type == "percentage":
            if changes["amount"] < 1 or changes["amount"] > 10000:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="percentage must be between 1 and 10000 basis points",
                )
        elif changes["amount"] < 1:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="fixed amount must be greater than zero",
            )

    if "name" in changes:
        changes["name"] = changes["name"].strip()

    for field, value in changes.items():
        setattr(rule, field, value)

    db.commit()
    db.refresh(rule)
    return rule


@router.delete("/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_split_rule(
    rule_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rule = (
        db.query(SplitRule)
        .filter(SplitRule.id == rule_id, SplitRule.user_id == current_user.id)
        .first()
    )
    if not rule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Split rule not found",
        )

    db.delete(rule)
    db.commit()