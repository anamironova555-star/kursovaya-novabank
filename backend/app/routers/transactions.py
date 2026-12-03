from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session
from app.database import get_db
from app import models, schemas
from app.security import get_current_user

router = APIRouter(prefix="/api/transactions", tags=["Переводы и транзакции"])

@router.get("", response_model=List[schemas.TransactionOut])
def list_transactions(
    search: Optional[str] = Query(default=None, description="Поиск по комментарию"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    query = db.query(models.Transaction)
    if current_user.role != "admin":
        user_acc_ids = [
            acc.id for acc in db.query(models.Account.id).filter(models.Account.user_id == current_user.id).all()
        ]
        query = query.filter(
            or_(
                models.Transaction.from_account_id.in_(user_acc_ids),
                models.Transaction.to_account_id.in_(user_acc_ids)
            )
        )
    if search:
        query = query.filter(models.Transaction.description.ilike(f"%{search}%"))

    return query.order_by(models.Transaction.created_at.desc()).offset(offset).limit(limit).all()

@router.post("/transfer", response_model=schemas.TransactionOut, status_code=status.HTTP_201_CREATED)
def make_transfer(
    transfer: schemas.TransferCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    from_acc = db.query(models.Account).filter(models.Account.id == transfer.from_account_id).first()
    if not from_acc:
        raise HTTPException(status_code=404, detail="Счёт списания не найден")
    if from_acc.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Вы можете переводить средства только со своих счетов")
    if from_acc.status != "active":
        raise HTTPException(status_code=400, detail="Счёт списания заблокирован или закрыт")

    to_acc = db.query(models.Account).filter(models.Account.account_number == transfer.to_account_number).first()
    if not to_acc:
        raise HTTPException(status_code=404, detail="Счёт получателя не найден")
    if to_acc.status != "active":
        raise HTTPException(status_code=400, detail="Счёт получателя заблокирован или закрыт")
    if from_acc.id == to_acc.id:
        raise HTTPException(status_code=400, detail="Нельзя выполнить перевод на тот же самый счёт")
    if from_acc.currency_code != to_acc.currency_code:
        raise HTTPException(status_code=400, detail="Валюты счетов списания и зачисления должны совпадать")
    if from_acc.balance < transfer.amount:
        raise HTTPException(status_code=400, detail="Недостаточно средств на счёте")

    # Атомарное обновление балансов в рамках единой транзакции БД
    from_acc.balance -= transfer.amount
    to_acc.balance += transfer.amount

    tx = models.Transaction(
        from_account_id=from_acc.id,
        to_account_id=to_acc.id,
        amount=transfer.amount,
        description=transfer.description or "Перевод средств",
        status="completed"
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)
    return tx
