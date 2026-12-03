import random
from typing import List
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app import models, schemas
from app.security import get_current_user, require_admin

router = APIRouter(prefix="/api/accounts", tags=["Банковские счета"])

def generate_account_number(db: Session) -> str:
    while True:
        num = "40817810" + "".join([str(random.randint(0, 9)) for _ in range(12)])
        if not db.query(models.Account).filter(models.Account.account_number == num).first():
            return num

@router.get("", response_model=List[schemas.AccountOut])
def list_accounts(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    if current_user.role == "admin":
        return db.query(models.Account).order_by(models.Account.id.desc()).all()
    return db.query(models.Account).filter(models.Account.user_id == current_user.id).all()

@router.post("", response_model=schemas.AccountOut, status_code=status.HTTP_201_CREATED)
def create_account(
    acc_in: schemas.AccountCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    acc = models.Account(
        account_number=generate_account_number(db),
        user_id=current_user.id,
        currency_code=acc_in.currency_code,
        title=acc_in.title,
        balance=acc_in.initial_deposit,
        status="active"
    )
    db.add(acc)
    db.commit()
    db.refresh(acc)

    if acc_in.initial_deposit > 0:
        tx = models.Transaction(
            from_account_id=None,
            to_account_id=acc.id,
            amount=acc_in.initial_deposit,
            description="Стартовое пополнение при открытии счёта",
            status="completed"
        )
        db.add(tx)
        db.commit()

    return acc

@router.patch("/{account_id}", response_model=schemas.AccountOut)
def rename_account(
    account_id: int,
    acc_in: schemas.AccountUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    acc = db.query(models.Account).filter(models.Account.id == account_id).first()
    if not acc:
        raise HTTPException(status_code=404, detail="Счёт не найден")
    if acc.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Нет прав на изменение данного счёта")

    acc.title = acc_in.title
    db.commit()
    db.refresh(acc)
    return acc

@router.patch("/{account_id}/status", response_model=schemas.AccountOut)
def update_account_status(
    account_id: int,
    status_in: schemas.AccountStatusUpdate,
    db: Session = Depends(get_db),
    admin: models.User = Depends(require_admin)
):
    acc = db.query(models.Account).filter(models.Account.id == account_id).first()
    if not acc:
        raise HTTPException(status_code=404, detail="Счёт не найден")

    acc.status = status_in.status
    db.commit()
    db.refresh(acc)
    return acc

@router.delete("/{account_id}", status_code=status.HTTP_204_NO_CONTENT)
def close_account(
    account_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    acc = db.query(models.Account).filter(models.Account.id == account_id).first()
    if not acc:
        raise HTTPException(status_code=404, detail="Счёт не найден")
    if acc.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Нет прав на закрытие данного счёта")
    if acc.balance > Decimal("0.00"):
        raise HTTPException(status_code=400, detail="Невозможно закрыть счёт с ненулевым балансом")

    acc.status = "closed"
    db.commit()
