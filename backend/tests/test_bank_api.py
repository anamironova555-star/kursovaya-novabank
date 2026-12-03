import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.database import Base, get_db
from app.seed import seed_database

SQLALCHEMY_TEST_URL = "sqlite:///./test_novabank.db"
engine = create_engine(SQLALCHEMY_TEST_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

@pytest.fixture(scope="module", autouse=True)
def setup_test_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    seed_database(db)
    db.close()
    yield
    Base.metadata.drop_all(bind=engine)

client = TestClient(app)

def get_token(email: str, password: str) -> str:
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200
    return res.json()["access_token"]

def test_login_success_and_fail():
    ok = client.post("/api/auth/login", json={"email": "ivanov@mail.ru", "password": "client123"})
    assert ok.status_code == 200
    assert "access_token" in ok.json()

    bad = client.post("/api/auth/login", json={"email": "ivanov@mail.ru", "password": "wrong"})
    assert bad.status_code == 401

def test_create_account_and_transfer():
    token = get_token("ivanov@mail.ru", "client123")
    headers = {"Authorization": f"Bearer {token}"}

    # Получаем счета клиента
    accs = client.get("/api/accounts", headers=headers).json()
    assert len(accs) >= 2
    from_id = accs[0]["id"]
    initial_balance = float(accs[0]["balance"])

    # Перевод клиенту Петровой (счёт 40817810000000002001)
    tr = client.post(
        "/api/transactions/transfer",
        headers=headers,
        json={
            "from_account_id": from_id,
            "to_account_number": "40817810000000002001",
            "amount": 1000.00,
            "description": "Тестовый перевод"
        }
    )
    assert tr.status_code == 201
    assert float(tr.json()["amount"]) == 1000.00

    # Проверка списания баланса
    accs_after = client.get("/api/accounts", headers=headers).json()
    new_balance = float([a for a in accs_after if a["id"] == from_id][0]["balance"])
    assert new_balance == initial_balance - 1000.00

def test_transfer_insufficient_funds():
    token = get_token("ivanov@mail.ru", "client123")
    headers = {"Authorization": f"Bearer {token}"}
    accs = client.get("/api/accounts", headers=headers).json()

    tr = client.post(
        "/api/transactions/transfer",
        headers=headers,
        json={
            "from_account_id": accs[0]["id"],
            "to_account_number": "40817810000000002001",
            "amount": 9999999.00,
            "description": "Попытка овердрафта"
        }
    )
    assert tr.status_code == 400
    assert "Недостаточно средств" in tr.json()["detail"]

def test_ticket_crud_and_admin_reply():
    client_token = get_token("ivanov@mail.ru", "client123")
    c_headers = {"Authorization": f"Bearer {client_token}"}

    # Создание тикета клиентом
    created = client.post(
        "/api/tickets",
        headers=c_headers,
        json={"subject": "Вопрос по карте", "message": "Как заказать перевыпуск карты?"}
    )
    assert created.status_code == 201
    ticket_id = created.json()["id"]

    # Ответ операциониста
    admin_token = get_token("admin@novabank.ru", "admin123")
    a_headers = {"Authorization": f"Bearer {admin_token}"}
    replied = client.patch(
        f"/api/tickets/{ticket_id}/reply",
        headers=a_headers,
        json={"status": "resolved", "admin_reply": "Перевыпуск доступен в личном кабинете бесплатно."}
    )
    assert replied.status_code == 200
    assert replied.json()["status"] == "resolved"
