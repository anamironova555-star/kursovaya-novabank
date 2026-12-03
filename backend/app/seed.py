from decimal import Decimal
from sqlalchemy.orm import Session
from app import models
from app.security import get_password_hash

def seed_database(db: Session):
    # Валюты
    currencies = [
        ("RUB", "Российский рубль"),
        ("USD", "Доллар США"),
        ("EUR", "Евро"),
    ]
    for code, name in currencies:
        if not db.query(models.Currency).filter_by(code=code).first():
            db.add(models.Currency(code=code, name=name))
    db.commit()

    # Если пользователи уже созданы - пропускаем
    if db.query(models.User).first():
        return

    admin = models.User(
        email="admin@novabank.ru",
        password_hash=get_password_hash("admin123"),
        full_name="Миронова Анна (Операционист)",
        phone="+79990000001",
        role="admin"
    )
    client1 = models.User(
        email="ivanov@mail.ru",
        password_hash=get_password_hash("client123"),
        full_name="Иванов Алексей Сергеевич",
        phone="+79991112233",
        role="client"
    )
    client2 = models.User(
        email="petrova@mail.ru",
        password_hash=get_password_hash("client123"),
        full_name="Петрова Мария Дмитриевна",
        phone="+79994445566",
        role="client"
    )
    db.add_all([admin, client1, client2])
    db.commit()
    db.refresh(client1)
    db.refresh(client2)

    acc1 = models.Account(
        account_number="40817810000000001001",
        user_id=client1.id,
        currency_code="RUB",
        title="Основной расчётный счёт",
        balance=Decimal("85400.00"),
        status="active"
    )
    acc2 = models.Account(
        account_number="40817810000000001002",
        user_id=client1.id,
        currency_code="RUB",
        title="Накопительный счёт",
        balance=Decimal("150000.00"),
        status="active"
    )
    acc3 = models.Account(
        account_number="40817810000000002001",
        user_id=client2.id,
        currency_code="RUB",
        title="Зарплатный счёт",
        balance=Decimal("42300.50"),
        status="active"
    )
    db.add_all([acc1, acc2, acc3])
    db.commit()
    db.refresh(acc1)
    db.refresh(acc3)

    tx1 = models.Transaction(
        from_account_id=None,
        to_account_id=acc1.id,
        amount=Decimal("90000.00"),
        description="Первоначальное зачисление средств",
        status="completed"
    )
    tx2 = models.Transaction(
        from_account_id=acc1.id,
        to_account_id=acc3.id,
        amount=Decimal("4600.00"),
        description="Перевод за совместный обед",
        status="completed"
    )
    db.add_all([tx1, tx2])

    ticket1 = models.SupportTicket(
        user_id=client1.id,
        subject="Увеличение суточного лимита переводов",
        message="Прошу повысить суточный лимит на переводы по основному счёту до 300 000 рублей.",
        status="open"
    )
    db.add(ticket1)
    db.commit()
