from dataclasses import dataclass
from sqlalchemy.orm import Session
from models import (
    Beneficiary,
    SplitRule,
    SplitRun,
    Transaction,
    Wallet,
)


@dataclass
class Allocation:
    rule_id: int
    destination_type: str
    destination_id: int
    amount: int
    name: str


@dataclass
class SplitPlan:
    total_amount: int
    allocations: list[Allocation]
    remainder: int


def calculate_split(
    rules: list[SplitRule],
    total_amount: int,
) -> SplitPlan:
    if total_amount <= 0:
        raise ValueError("total_amount must be greater than zero")

    active_rules = [
        rule
        for rule in rules
        if rule.is_active
        and rule.destination_type in {"wallet", "beneficiary"}
        and rule.amount > 0
    ]

    allocations = []
    allocated_amount = 0

    for rule in active_rules:
        if rule.split_type == "percentage":
            amount = (total_amount * rule.amount) // 10000
        elif rule.split_type == "fixed":
            amount = min(rule.amount, total_amount - allocated_amount)
        else:
            continue

        if amount <= 0:
            continue

        allocations.append(
            Allocation(
                rule_id=rule.id,
                destination_type=rule.destination_type,
                destination_id=rule.destination_id,
                amount=amount,
                name=rule.name,
            )
        )
        allocated_amount += amount

        if allocated_amount >= total_amount:
            break

    return SplitPlan(
        total_amount=total_amount,
        allocations=allocations,
        remainder=total_amount - allocated_amount,
    )


def execute_split(
    db: Session,
    user_id: int,
    total_amount: int,
    trigger_type: str = "manual",
    income_transaction_id: str | None = None,
) -> SplitRun:
    if total_amount <= 0:
        raise ValueError("total_amount must be greater than zero")

    if income_transaction_id:
        existing = (
            db.query(SplitRun)
            .filter(SplitRun.income_transaction_id == income_transaction_id)
            .first()
        )
        if existing:
            return existing

    rules = (
        db.query(SplitRule)
        .filter(SplitRule.user_id == user_id, SplitRule.is_active.is_(True))
        .order_by(SplitRule.order, SplitRule.id)
        .all()
    )
    plan = calculate_split(rules, total_amount)

    run = SplitRun(
        user_id=user_id,
        income_transaction_id=income_transaction_id,
        total_amount=total_amount,
        status="completed",
        trigger_type=trigger_type,
    )
    db.add(run)
    db.flush()

    for allocation in plan.allocations:
        transaction = Transaction(
            user_id=user_id,
            split_run_id=run.id,
            transaction_type=allocation.destination_type,
            amount=allocation.amount,
            status="completed",
            reference=f"SPLIT-{run.id}-{allocation.rule_id}",
            description=allocation.name,
        )

        if allocation.destination_type == "wallet":
            wallet = (
                db.query(Wallet)
                .filter(
                    Wallet.id == allocation.destination_id,
                    Wallet.user_id == user_id,
                )
                .first()
            )
            if not wallet:
                raise ValueError("Destination wallet not found")

            transaction.destination_wallet_id = wallet.id
            wallet.balance += allocation.amount
        else:
            beneficiary = (
                db.query(Beneficiary)
                .filter(
                    Beneficiary.id == allocation.destination_id,
                    Beneficiary.user_id == user_id,
                )
                .first()
            )
            if not beneficiary:
                raise ValueError("Destination beneficiary not found")

            transaction.destination_beneficiary_id = beneficiary.id

        db.add(transaction)

    db.commit()
    db.refresh(run)
    return run