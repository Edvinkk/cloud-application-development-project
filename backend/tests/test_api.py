import pytest
from fastapi.testclient import TestClient
from backend import main


# Create a temporary database for each test
@pytest.fixture
def client(tmp_path, monkeypatch):
    test_database = tmp_path / "test_vehicles.db"
    monkeypatch.setattr(main, "DATABASE", test_database)

    with TestClient(main.app) as test_client:
        yield test_client


# Sample vehicle used throughout the tests
@pytest.fixture
def vehicle():
    return {
        "registration": "151-D-12345",
        "make": "BMW",
        "model": "118i",
        "year": 2015,
        "mileage_km": 185000,
        "next_service_km": 190000
    }


# Sample maintenance record
@pytest.fixture
def maintenance():
    return {
        "service_date": "2026-12-10",
        "description": "Oil and filter change",
        "mileage_km": 180000,
        "cost_cents": 12050
    }


# Check that a vehicle can be added
def test_add_vehicle(client, vehicle):
    response = client.post("/api/vehicles", json=vehicle)

    assert response.status_code == 201
    assert response.json()["registration"] == "151-D-12345"
    assert response.json()["make"] == "BMW"


# Check that saved vehicles are returned from the database
def test_get_vehicles(client, vehicle):
    client.post("/api/vehicles", json=vehicle)

    response = client.get("/api/vehicles")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["model"] == "118i"


# Check that duplicate registrations are rejected
def test_duplicate_registration(client, vehicle):
    client.post("/api/vehicles", json=vehicle)
    response = client.post("/api/vehicles", json=vehicle)

    assert response.status_code == 409


# Check that vehicle details can be updated
def test_update_vehicle(client, vehicle):
    saved = client.post("/api/vehicles", json=vehicle)
    vehicle_id = saved.json()["id"]

    vehicle["mileage_km"] = 189000

    response = client.put(
        f"/api/vehicles/{vehicle_id}",
        json=vehicle
    )

    assert response.status_code == 200
    assert response.json()["mileage_km"] == 189000


# Check that a deleted vehicle is removed from the database
def test_delete_vehicle(client, vehicle):
    saved = client.post("/api/vehicles", json=vehicle)
    vehicle_id = saved.json()["id"]

    response = client.delete(f"/api/vehicles/{vehicle_id}")

    assert response.status_code == 200
    assert client.get("/api/vehicles").json() == []


# Check that negative mileage is rejected
def test_negative_mileage(client, vehicle):
    vehicle["mileage_km"] = -100

    response = client.post("/api/vehicles", json=vehicle)

    assert response.status_code == 422


# Check that an invalid vehicle year is rejected
def test_invalid_year(client, vehicle):
    vehicle["year"] = 1800

    response = client.post("/api/vehicles", json=vehicle)

    assert response.status_code == 422


# Check that an empty registration is rejected
def test_empty_registration(client, vehicle):
    vehicle["registration"] = ""

    response = client.post("/api/vehicles", json=vehicle)

    assert response.status_code == 422


# Check that a maintenance record can be added to a vehicle
def test_add_maintenance(client, vehicle, maintenance):
    saved = client.post("/api/vehicles", json=vehicle)
    vehicle_id = saved.json()["id"]

    response = client.post(
        f"/api/vehicles/{vehicle_id}/maintenance",
        json=maintenance
    )

    assert response.status_code == 201
    assert response.json()["description"] == "Oil and filter change"
    assert response.json()["vehicle_id"] == vehicle_id


# Check that the service history is returned
def test_get_maintenance(client, vehicle, maintenance):
    saved = client.post("/api/vehicles", json=vehicle)
    vehicle_id = saved.json()["id"]

    url = f"/api/vehicles/{vehicle_id}/maintenance"

    client.post(url, json=maintenance)
    response = client.get(url)

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["cost_cents"] == 12050


# Check that an existing maintenance record can be updated
def test_update_maintenance(client, vehicle, maintenance):
    saved = client.post("/api/vehicles", json=vehicle)
    vehicle_id = saved.json()["id"]

    url = f"/api/vehicles/{vehicle_id}/maintenance"

    record = client.post(url, json=maintenance)
    record_id = record.json()["id"]

    maintenance["cost_cents"] = 15000

    response = client.put(
        f"{url}/{record_id}",
        json=maintenance
    )

    assert response.status_code == 200
    assert response.json()["cost_cents"] == 15000


# Check that a maintenance record can be deleted
def test_delete_maintenance(client, vehicle, maintenance):
    saved = client.post("/api/vehicles", json=vehicle)
    vehicle_id = saved.json()["id"]

    url = f"/api/vehicles/{vehicle_id}/maintenance"

    record = client.post(url, json=maintenance)
    record_id = record.json()["id"]

    response = client.delete(f"{url}/{record_id}")

    assert response.status_code == 200
    assert client.get(url).json() == []


# Check that negative maintenance costs are rejected
def test_negative_maintenance_cost(client, vehicle, maintenance):
    saved = client.post("/api/vehicles", json=vehicle)
    vehicle_id = saved.json()["id"]

    maintenance["cost_cents"] = -500

    response = client.post(
        f"/api/vehicles/{vehicle_id}/maintenance",
        json=maintenance
    )

    assert response.status_code == 422


# Check that multiple maintenance costs are added correctly
def test_total_spending(client, vehicle, maintenance):
    saved = client.post("/api/vehicles", json=vehicle)
    vehicle_id = saved.json()["id"]

    url = f"/api/vehicles/{vehicle_id}/maintenance"

    client.post(url, json=maintenance)

    maintenance["description"] = "Brake replacement"
    maintenance["cost_cents"] = 20000

    client.post(url, json=maintenance)

    response = client.get(f"/api/vehicles/{vehicle_id}/spending")

    assert response.status_code == 200
    assert response.json()["total_spent_cents"] == 32050


# Check that a vehicle with no maintenance records returns zero spending
def test_zero_spending(client, vehicle):
    saved = client.post("/api/vehicles", json=vehicle)
    vehicle_id = saved.json()["id"]

    response = client.get(f"/api/vehicles/{vehicle_id}/spending")

    assert response.status_code == 200
    assert response.json()["total_spent_cents"] == 0


# Check that the service reminder library works through the API
def test_service_reminder(client, vehicle):
    saved = client.post("/api/vehicles", json=vehicle)
    vehicle_id = saved.json()["id"]

    response = client.get(
        f"/api/vehicles/{vehicle_id}/service-reminder"
    )

    assert response.status_code == 200
    assert response.json()["status"] == "Upcoming"
    assert response.json()["remaining_km"] == 5000


# Check that a vehicle can have no service reminder
def test_service_reminder_not_set(client, vehicle):
    vehicle["next_service_km"] = None

    saved = client.post("/api/vehicles", json=vehicle)
    vehicle_id = saved.json()["id"]

    response = client.get(
        f"/api/vehicles/{vehicle_id}/service-reminder"
    )

    assert response.status_code == 200
    assert response.json()["status"] == "Not set"


# Check that a vehicle which does not exist returns 404
def test_vehicle_not_found(client):
    response = client.delete("/api/vehicles/999")

    assert response.status_code == 404