from fastapi import FastAPI
from database import engine, Base
from routers import users, wallets
from routers import users, wallets, beneficiaries
from routers import users, wallets, beneficiaries, split_rules
from routers import users, wallets, beneficiaries, split_rules, splits
from routers import users, wallets, beneficiaries, split_rules, splits, transactions
from routers import (
    users,
    wallets,
    beneficiaries,
    split_rules,
    splits,
    transactions,
    income,
)

Base.metadata.create_all(bind=engine)


app = FastAPI(
    title="PaySplit API",
    description="Automatically splits incoming salary into multiple destinations.",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.include_router(users.router)
app.include_router(wallets.router)
app.include_router(beneficiaries.router)
app.include_router(split_rules.router)
app.include_router(splits.router)
app.include_router(transactions.router)
app.include_router(income.router)


@app.get("/", tags=["Health"])
def root():
    return {
        "name": "PaySplit API",
        "version": "0.1.0",
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "healthy"}