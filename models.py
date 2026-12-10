from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from database import Base
from datetime import datetime
import enum


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    full_name = Column(String, nullable=False)
    hashed_password = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    kyc_status = Column(String, default="pending")
    kyc_tier = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    wallets = relationship("Wallet", back_populates="owner")
    beneficiaries = relationship("Beneficiary", back_populates="owner")
    split_rules = relationship("SplitRule", back_populates="owner")


class KYCRecord(Base):
    __tablename__ = "kyc_records"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    kyc_type = Column(String)
    kyc_value = Column(String)
    status = Column(String, default="pending")
    provider_reference = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)


class Wallet(Base):
    __tablename__ = "wallets"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String, nullable=False)
    balance = Column(Integer, default=0)
    wallet_type = Column(String, default="savings")
    created_at = Column(DateTime, default=datetime.utcnow)

    owner = relationship("User", back_populates="wallets")


class Beneficiary(Base):
    __tablename__ = "beneficiaries"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    full_name = Column(String, nullable=False)
    bank_name = Column(String, nullable=False)
    account_number = Column(String, nullable=False)
    provider_recipient_code = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)

    owner = relationship("User", back_populates="beneficiaries")


class SplitRule(Base):
    __tablename__ = "split_rules"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String, nullable=False)
    split_type = Column(String, nullable=False)
    amount = Column(Integer, nullable=False)
    destination_type = Column(String, nullable=False)
    destination_id = Column(Integer, nullable=False)
    is_active = Column(Boolean, default=True)
    order = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

    owner = relationship("User", back_populates="split_rules")


class IncomeSource(Base):
    __tablename__ = "income_sources"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    paystack_customer_code = Column(String)
    dedicated_account_number = Column(String)
    dedicated_account_bank = Column(String)
    dedicated_account_name = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)


class SplitRun(Base):
    __tablename__ = "split_runs"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    income_transaction_id = Column(String, unique=True)
    total_amount = Column(Integer, nullable=False)
    status = Column(String, default="pending")
    trigger_type = Column(String, default="automatic")
    created_at = Column(DateTime, default=datetime.utcnow)


class Transaction(Base):
    __tablename__ = "transactions"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    split_run_id = Column(Integer, ForeignKey("split_runs.id"), nullable=True)
    transaction_type = Column(String, nullable=False)
    amount = Column(Integer, nullable=False)
    status = Column(String, default="pending")
    reference = Column(String, unique=True)
    description = Column(Text)
    destination_wallet_id = Column(Integer, ForeignKey("wallets.id"), nullable=True)
    destination_beneficiary_id = Column(Integer, ForeignKey("beneficiaries.id"), nullable=True)
    provider_reference = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)

class WebhookEvent(Base):
    __tablename__ = "webhook_events"
    id = Column(Integer, primary_key=True, index=True)
    event_type = Column(String, nullable=False)
    reference = Column(String, unique=True, nullable=False)
    payload = Column(Text)
    processed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)