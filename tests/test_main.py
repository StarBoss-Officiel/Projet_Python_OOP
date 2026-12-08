import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app import main
from app.database.connection import Base


@pytest.fixture
def client(tmp_path, monkeypatch):
    database_path = tmp_path / "test.db"

    test_engine = create_engine(
        f"sqlite:///{database_path}",
        connect_args={"check_same_thread": False}
    )

    TestSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=test_engine
    )

    # Remplacement de la session et de l'initialisation de la vraie DB
    monkeypatch.setattr(main, "SessionLocal", TestSessionLocal)
    monkeypatch.setattr(
        main,
        "init_db",
        lambda: Base.metadata.create_all(bind=test_engine)
    )

    main.equipments.clear()

    with TestClient(main.app) as test_client:
        yield test_client

    main.equipments.clear()
    test_engine.dispose()


def create_test_equipment(client, name="Test serveur"):
    return client.post(
        "/equipments",
        json={
            "name": name,
            "ip_address": "192.168.1.200",
            "os": "Linux",
            "ssh_username": "test",
            "ssh_password": "test"
        }
    )

def test_home(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {"message": "API de supervision"}


def test_get_equipments(client):
    response = client.get("/equipments")

    assert response.status_code == 200

    names = [equipment["name"] for equipment in response.json()]

    assert "Google" in names
    assert "Cloudflare" in names


def test_add_equipment(client):
    response = create_test_equipment(client)

    assert response.status_code == 200
    assert response.json()["name"] == "Test serveur"

    # Vérification que l'équipement est bien enregistré en mémoire
    equipments = client.get("/equipments").json()

    assert any(e["name"] == "Test serveur" for e in equipments)


def test_add_duplicate_equipment(client):
    create_test_equipment(client)

    response = create_test_equipment(client)

    assert response.status_code == 409


def test_get_equipment(client):
    create_test_equipment(client)

    response = client.get("/equipments/Test serveur")

    assert response.status_code == 200
    assert response.json()["name"] == "Test serveur"
    assert response.json()["ip_address"] == "192.168.1.200"


def test_get_unknown_equipment(client):
    response = client.get("/equipments/Inconnu")

    assert response.status_code == 404


def test_update_equipment(client):
    create_test_equipment(client)

    response = client.put(
        "/equipments/Test serveur",
        json={
            "name": "Serveur modifié",
            "ip_address": "192.168.1.210",
            "os": "Linux",
            "ssh_username": "admin",
            "ssh_password": "password"
        }
    )

    assert response.status_code == 200

    updated = client.get("/equipments/Serveur modifié")

    assert updated.status_code == 200
    assert updated.json()["ip_address"] == "192.168.1.210"


def test_delete_equipment(client):
    create_test_equipment(client)

    response = client.delete("/equipments/Test serveur")

    assert response.status_code == 200

    response = client.get("/equipments/Test serveur")

    assert response.status_code == 404


def test_delete_unknown_equipment(client):
    response = client.delete("/equipments/Inconnu")

    assert response.status_code == 404

def test_get_verifications(client):
    create_test_equipment(client)

    response = client.get("/equipments/Test serveur/verification")

    assert response.status_code == 200
    assert "equipment" in response.json()
    assert "commands" in response.json()


def test_add_verification(client):
    create_test_equipment(client)

    response = client.post(
        "/equipments/Test serveur/verification",
        json={
            "name": "uptime",
            "command": "uptime"
        }
    )

    assert response.status_code == 200
    assert response.json()["name"] == "uptime"

    commands = client.get(
        "/equipments/Test serveur/verification"
    ).json()["commands"]

    assert "uptime" in commands


def test_delete_verification(client):
    create_test_equipment(client)

    client.post(
        "/equipments/Test serveur/verification",
        json={
            "name": "uptime",
            "command": "uptime"
        }
    )

    response = client.delete(
        "/equipments/Test serveur/verification/uptime"
    )

    assert response.status_code == 200

    commands = client.get(
        "/equipments/Test serveur/verification"
    ).json()["commands"]

    assert "uptime" not in commands


def test_delete_unknown_verification(client):
    create_test_equipment(client)

    response = client.delete(
        "/equipments/Test serveur/verification/inconnu"
    )

    assert response.status_code == 404

def test_check_equipments(client, monkeypatch):
    # Simule un ping réussi pour tous les équipements
    def fake_check_all(equipments):
        for equipment in equipments:
            equipment.update_status(True)

    monkeypatch.setattr(
        main.ping_service,
        "check_all",
        fake_check_all
    )

    response = client.post("/equipments/check")

    assert response.status_code == 200
    assert all(e["status"] is True for e in response.json())


def test_check_one_equipment(client, monkeypatch):
    create_test_equipment(client)

    monkeypatch.setattr(
        main.ping_service,
        "check_equipment",
        lambda equipment: True
    )

    response = client.post("/equipments/Test serveur/check")

    assert response.status_code == 200
    assert response.json()["status"] is True


def test_check_unknown_equipment(client):
    response = client.post("/equipments/Inconnu/check")

    assert response.status_code == 404


def test_check_system(client, monkeypatch):
    create_test_equipment(client)

    equipment = next(
        e for e in main.equipments if e.name == "Test serveur"
    )
    equipment.update_status(True)

    monkeypatch.setattr( #permet de remplacer la fonction pour pas vraiment executer le ssh
        main.ssh_service,
        "execute",
        lambda equipment, command: (True, "Résultat de test", "")
    )

    response = client.get("/equipments/Test serveur/system")

    assert response.status_code == 200
    assert response.json()["equipment"] == "Test serveur"
    assert "cpu" not in response.json()["results"] or isinstance(
        response.json()["results"], dict
    )


def test_check_system_offline(client):
    create_test_equipment(client)

    response = client.get("/equipments/Test serveur/system")

    assert response.status_code == 400


def test_check_system_unknown_equipment(client):
    response = client.get("/equipments/Inconnu/system")

    assert response.status_code == 404
