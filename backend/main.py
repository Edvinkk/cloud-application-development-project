import sqlite3
from contextlib import asynccontextmanager, closing
from datetime import date
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, StringConstraints

DATABASE = Path(__file__).with_name("vehicles.db")

Text = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=100),
]


def connect_db() -> sqlite3.Connection:
    db = sqlite3.connect(DATABASE)

    # SQLite needs foreign keys enabled for each connection
    db.execute("PRAGMA foreign_keys = ON")
    return db


class VehicleInput(BaseModel):
    # Store registrations in uppercase so different casing cannot create duplicates
    registration: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            to_upper=True,
            min_length=1,
            max_length=20,
        ),
    ]
    make: Text
    model: Text
    year: int = Field(ge=1886, le=date.today().year + 1)
    mileage_km: int = Field(ge=0)


class Vehicle(VehicleInput):
    id: int


class MaintenanceInput(BaseModel):
    service_date: date
    description: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=500),
    ]

    # Record the mileage when the work was done
    mileage_km: int = Field(ge=0)

    # Store costs in cents so totals can be calculated exactly
    cost_cents: int = Field(ge=0)


# Include both IDs when returning a saved maintenance record
class MaintenanceRecord(MaintenanceInput):
    id: int
    vehicle_id: int


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create any missing tables when the app starts
    with closing(connect_db()) as db, db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS vehicles (
                id INTEGER PRIMARY KEY,
                registration TEXT NOT NULL UNIQUE,
                make TEXT NOT NULL,
                model TEXT NOT NULL,
                year INTEGER NOT NULL,
                mileage_km INTEGER NOT NULL CHECK (mileage_km >= 0)
            )
        """)

        # Deleting a vehicle also deletes its maintenance records
        db.execute("""
            CREATE TABLE IF NOT EXISTS maintenance_records (
                id INTEGER PRIMARY KEY,
                vehicle_id INTEGER NOT NULL REFERENCES vehicles(id) ON DELETE CASCADE,
                service_date TEXT NOT NULL,
                description TEXT NOT NULL,
                mileage_km INTEGER NOT NULL CHECK (mileage_km >= 0),
                cost_cents INTEGER NOT NULL CHECK (cost_cents >= 0)
            )
        """)

    yield


app = FastAPI(title="Vehicle Maintenance and Expense Tracker", lifespan=lifespan)


@app.post("/api/vehicles", status_code=201)
def add_vehicle(vehicle: VehicleInput) -> Vehicle:
    values = vehicle.model_dump()

    with closing(connect_db()) as db, db:
        cursor = db.execute("""
            INSERT INTO vehicles (registration, make, model, year, mileage_km)
            VALUES (:registration, :make, :model, :year, :mileage_km)
            ON CONFLICT(registration) DO NOTHING
        """, values)

        # SQLite skips the insert if the registration is already saved
        if cursor.rowcount == 0:
            raise HTTPException(409, "A vehicle with this registration already exists.")

        return Vehicle(id=cursor.lastrowid, **values)


@app.get("/api/vehicles")
def list_vehicles() -> list[Vehicle]:
    with closing(connect_db()) as db:
        # Use column names to match each row to the Vehicle fields
        db.row_factory = sqlite3.Row
        rows = db.execute("SELECT * FROM vehicles ORDER BY id")
        return [Vehicle(**dict(row)) for row in rows]


@app.put("/api/vehicles/{vehicle_id}")
def update_vehicle(vehicle_id: int, vehicle: VehicleInput) -> Vehicle:
    values = vehicle.model_dump()
    values["id"] = vehicle_id

    try:
        with closing(connect_db()) as db, db:
            cursor = db.execute("""
                UPDATE vehicles
                SET registration = :registration,
                    make = :make,
                    model = :model,
                    year = :year,
                    mileage_km = :mileage_km
                WHERE id = :id
            """, values)

            # Check if the vehicle ID matched a saved vehicle
            if cursor.rowcount == 0:
                raise HTTPException(404, "Vehicle not found")

    except sqlite3.IntegrityError as error:
        # Another vehicle already has this registration
        if "UNIQUE constraint failed: vehicles.registration" in str(error):
            raise HTTPException(
                409, "A vehicle with this registration already exists"
            ) from error
        raise

    return Vehicle(**values)


@app.delete("/api/vehicles/{vehicle_id}")
def delete_vehicle(vehicle_id: int) -> dict[str, str]:
    with closing(connect_db()) as db, db:
        cursor = db.execute(
            "DELETE FROM vehicles WHERE id = ?",
            (vehicle_id,),
        )

        if cursor.rowcount == 0:
            raise HTTPException(404, "Vehicle not found")

    return {"message": "Vehicle deleted"}


@app.post("/api/vehicles/{vehicle_id}/maintenance", status_code=201)
def add_maintenance(vehicle_id: int, record: MaintenanceInput) -> MaintenanceRecord:
    # Convert the service date to YYYY-MM-DD for SQLite
    values = record.model_dump(mode="json")

    # Use the vehicle ID from the URL to link the service to the vehicle
    values["vehicle_id"] = vehicle_id

    with closing(connect_db()) as db, db:
        # Only insert the record if the vehicle exists
        cursor = db.execute("""
            INSERT INTO maintenance_records
                (vehicle_id, service_date, description, mileage_km, cost_cents)
            SELECT id, :service_date, :description, :mileage_km, :cost_cents
            FROM vehicles
            WHERE id = :vehicle_id
        """, values)

        # Zero rows means the vehicle ID was not found
        if cursor.rowcount == 0:
            raise HTTPException(404, "Vehicle not found")

        # Return the ID SQLite assigned to the new maintenance record
        return MaintenanceRecord(id=cursor.lastrowid, **values)


@app.get("/api/vehicles/{vehicle_id}/maintenance")
def list_maintenance(vehicle_id: int) -> list[MaintenanceRecord]:
    with closing(connect_db()) as db:
        db.row_factory = sqlite3.Row

        # Check the vehicle first because a saved vehicle can have an empty history
        vehicle = db.execute(
            "SELECT id FROM vehicles WHERE id = ?",
            (vehicle_id,),
        ).fetchone()

        if vehicle is None:
            raise HTTPException(404, "Vehicle not found")

        # Show the latest service first and use the higher ID for services on the same day
        rows = db.execute("""
            SELECT id, vehicle_id, service_date, description, mileage_km, cost_cents
            FROM maintenance_records
            WHERE vehicle_id = ?
            ORDER BY service_date DESC, id DESC
        """, (vehicle_id,))

        # Convert each database row into a maintenance record for the response
        return [MaintenanceRecord(**dict(row)) for row in rows]


@app.put("/api/vehicles/{vehicle_id}/maintenance/{record_id}")
def update_maintenance(
    vehicle_id: int,
    record_id: int,
    record: MaintenanceInput,
) -> MaintenanceRecord:
    # Take the service details from the request body and both IDs from the URL
    values = record.model_dump(mode="json")
    values["vehicle_id"] = vehicle_id
    values["id"] = record_id

    with closing(connect_db()) as db, db:
        # Match both IDs so the record belongs to the selected vehicle
        cursor = db.execute("""
            UPDATE maintenance_records
            SET service_date = :service_date,
                description = :description,
                mileage_km = :mileage_km,
                cost_cents = :cost_cents
            WHERE vehicle_id = :vehicle_id AND id = :id
        """, values)

        # Return 404 if this vehicle has no record with the given ID
        if cursor.rowcount == 0:
            raise HTTPException(404, "Maintenance record not found for this vehicle")

    return MaintenanceRecord(**values)


@app.delete("/api/vehicles/{vehicle_id}/maintenance/{record_id}")
def delete_maintenance(vehicle_id: int, record_id: int) -> dict[str, str]:
    with closing(connect_db()) as db, db:
        # Match both IDs so only this vehicle's record can be deleted
        cursor = db.execute("""
            DELETE FROM maintenance_records
            WHERE vehicle_id = ? AND id = ?
        """, (vehicle_id, record_id))

        if cursor.rowcount == 0:
            raise HTTPException(404, "Maintenance record not found for this vehicle")

    return {"message": "Maintenance record deleted"}

@app.get("/api/vehicles/{vehicle_id}/spending")
def get_vehicle_spending(vehicle_id: int) -> dict[str, int]:
    with closing(connect_db()) as db:
        db.row_factory = sqlite3.Row

        # Include vehicles with no maintenance records and return zero for their total
        row = db.execute("""
            SELECT vehicles.id AS vehicle_id,
                   COALESCE(SUM(maintenance_records.cost_cents), 0) AS total_spent_cents
            FROM vehicles
            LEFT JOIN maintenance_records ON maintenance_records.vehicle_id = vehicles.id
            WHERE vehicles.id = ?
            GROUP BY vehicles.id
        """, (vehicle_id,)).fetchone()

        if row is None:
            raise HTTPException(404, "Vehicle not found")

        return dict(row)