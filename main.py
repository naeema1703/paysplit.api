from contextlib import asynccontextmanager
from datetime import datetime, timezone
from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI
from database import engine, Base, SessionLocal
from models import User, Wallet
from routers import (
    users,
    wallets,
    beneficiaries,
    split_rules,
    splits,
    transactions,
    income,
    kyc,
    webhooks,
)
from services.split_engine import execute_split

Base.metadata.create_all(bind=engine)

def run_scheduled_pay_cycles():
    db = SessionLocal()
    try:
        cycle_tag = datetime.now(timezone.utc).strftime("%Y-%m")
        verified_users = db.query(User).filter(User.kyc_tier >= 1, User.is_active.is_(True)).all()
        for user in verified_users:
            collection = (
                db.query(Wallet)
                .filter(Wallet.user_id == user.id, Wallet.wallet_type == "collection")
                .first()
            )
            if collection and collection.balance > 0:
                cycle_id = f"AUTO-CYCLE-{user.id}-{cycle_tag}"
                execute_split(
                    db=db,
                    user_id=user.id,
                    total_amount=collection.balance,
                    trigger_type="scheduled",
                    income_transaction_id=cycle_id,
                )
    finally:
        db.close()

scheduler = BackgroundScheduler()

@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler.add_job(run_scheduled_pay_cycles, "interval", hours=24, id="paysplit_cycle", replace_existing=True)
    scheduler.start()
    yield
    scheduler.shutdown(wait=False)

app = FastAPI(
    title="PaySplit API",
    description="Automatically routes incoming salary into savings and beneficiary accounts based on user-defined rules.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.include_router(users.router)
app.include_router(kyc.router)
app.include_router(wallets.router)
app.include_router(beneficiaries.router)
app.include_router(split_rules.router)
app.include_router(splits.router)
app.include_router(transactions.router)
app.include_router(income.router)
app.include_router(webhooks.router)

@app.get("/", tags=["Health"])
def root():
    return {
        "name": "PaySplit API",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
        "openapi": "/openapi.json",
    }

@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "healthy"}
