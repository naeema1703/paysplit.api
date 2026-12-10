from pydantic import BaseModel, EmailStr
from typing import Optional


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str
    password: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: int
    email: str
    full_name: str
    kyc_status: str
    kyc_tier: int

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class KYCRequest(BaseModel):
    kyc_type: str
    kyc_value: str


class KYCResponse(BaseModel):
    status: str
    tier: int
    message: str


class WalletCreate(BaseModel):
    name: str
    wallet_type: str = "savings"


class WalletResponse(BaseModel):
    id: int
    name: str
    balance: int
    wallet_type: str

    class Config:
        from_attributes = True


class BeneficiaryCreate(BaseModel):
    full_name: str
    bank_name: str
    account_number: str


class BeneficiaryResponse(BaseModel):
    id: int
    full_name: str
    bank_name: str
    account_number: str

    class Config:
        from_attributes = True


class SplitRuleCreate(BaseModel):
    name: str
    split_type: str
    amount: int
    destination_type: str
    destination_id: int


class SplitRuleUpdate(BaseModel):
    name: Optional[str] = None
    amount: Optional[int] = None
    is_active: Optional[bool] = None


class SplitRuleResponse(BaseModel):
    id: int
    name: str
    split_type: str
    amount: int
    destination_type: str
    destination_id: int
    is_active: bool
    order: int

    class Config:
        from_attributes = True


class IncomeSourceResponse(BaseModel):
    dedicated_account_number: str
    dedicated_account_bank: str
    dedicated_account_name: str


class TransactionResponse(BaseModel):
    id: int
    transaction_type: str
    amount: int
    status: str
    reference: str
    description: Optional[str] = None

    class Config:
        from_attributes = True


class ManualSplitRequest(BaseModel):
    amount: int

class WalletUpdate(BaseModel):
    name: Optional[str] = None
    wallet_type: Optional[str] = None 

class BeneficiaryCreate(BaseModel):
    full_name: str
    bank_name: str
    account_number: str


class BeneficiaryUpdate(BaseModel):
    full_name: Optional[str] = None
    bank_name: Optional[str] = None
    account_number: Optional[str] = None


class BeneficiaryResponse(BaseModel):
    id: int
    full_name: str
    bank_name: str
    account_number: str
    provider_recipient_code: Optional[str] = None

    class Config:
        from_attributes = True    
class SplitRuleCreate(BaseModel):
    name: str
    split_type: str
    amount: int
    destination_type: str
    destination_id: int


class SplitRuleUpdate(BaseModel):
    name: Optional[str] = None
    amount: Optional[int] = None
    is_active: Optional[bool] = None
    order: Optional[int] = None


class SplitRuleResponse(BaseModel):
    id: int
    name: str
    split_type: str
    amount: int
    destination_type: str
    destination_id: int
    is_active: bool
    order: int

    class Config:
        from_attributes = True

class ManualSplitRequest(BaseModel):
    amount: int


class AllocationResponse(BaseModel):
    rule_id: int
    name: str
    destination_type: str
    destination_id: int
    amount: int


class SplitRunResponse(BaseModel):
    id: int
    total_amount: int
    status: str
    trigger_type: str
    allocations: list[AllocationResponse]
    remainder: int

    class Config:
        from_attributes = True        

class TransactionListResponse(BaseModel):
    items: list[TransactionResponse]
    count: int


class WalletBalanceResponse(BaseModel):
    wallet_id: int
    wallet_name: str
    balance: int
    currency: str = "NGN"        