from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from app.database import engine, Base, SessionLocal, get_db
from app.seed import seed_database
from app.routers import auth, accounts, transactions, tickets
from app import models
from app.security import require_admin

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield

app = FastAPI(
    title="NovaBank API - Оптимизация работы Банка",
    description="REST API веб-приложения для дистанционного управления счетами, переводами и обращениями клиентов",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(accounts.router)
app.include_router(transactions.router)
app.include_router(tickets.router)

@app.get("/api/admin/stats", tags=["Администрирование"])
def get_admin_stats(db: Session = Depends(get_db), admin: models.User = Depends(require_admin)):
    return {
        "total_users": db.query(models.User).count(),
        "total_accounts": db.query(models.Account).count(),
        "active_accounts": db.query(models.Account).filter(models.Account.status == "active").count(),
        "blocked_accounts": db.query(models.Account).filter(models.Account.status == "blocked").count(),
        "total_transactions": db.query(models.Transaction).count(),
        "open_tickets": db.query(models.SupportTicket).filter(models.SupportTicket.status == "open").count(),
    }

@app.get("/api/health", tags=["Система"])
def health_check():
    return {"status": "ok", "service": "NovaBank API"}
