import hashlib
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from database import get_db
from models import User, KYCRecord
from schemas import KYCRequest, KYCResponse
from auth import get_current_user
from services.dojah import DojahError, verify_nigerian_kyc

router = APIRouter(prefix="/api/v1/kyc", tags=["KYC Verification"])

@router.post("/verify", response_model=KYCResponse)
async def verify_kyc(
    payload: KYCRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.kyc_status == "verified" and current_user.kyc_tier >= 1:
        return KYCResponse(
            status="verified",
            tier=current_user.kyc_tier,
            message="User identity is already verified.",
        )

    try:
        result = await verify_nigerian_kyc(payload.kyc_type, payload.kyc_value)
    except DojahError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"KYC verification failed: {exc}",
        )

    masked_value = f"*******{payload.kyc_value.strip()[-4:]}"
    id_hash = hashlib.sha256(payload.kyc_value.strip().encode()).hexdigest()

    record = KYCRecord(
        user_id=current_user.id,
        kyc_type=payload.kyc_type.strip().upper(),
        kyc_value=masked_value,
        status="verified",
        provider_reference=f"{result['provider_reference']}:{id_hash[:12]}",
    )
    current_user.kyc_status = "verified"
    current_user.kyc_tier = 1
    db.add(record)
    db.commit()

    return KYCResponse(
        status="verified",
        tier=1,
        message="Identity and liveness verified via Dojah Sandbox. Disbursements unlocked.",
    )

@router.get("/status", response_model=KYCResponse)
def get_kyc_status(current_user: User = Depends(get_current_user)):
    return KYCResponse(
        status=current_user.kyc_status,
        tier=current_user.kyc_tier,
        message="Tier 1 verified (full access)" if current_user.kyc_tier >= 1 else "Tier 0 unverified (disbursements blocked)",
    )
