import sqlite3
from contextlib import asynccontextmanager, closing
from datetime import date
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, StringConstraints

DATABASE = Path(__file__).with_name("vehicles.db")
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class VehicleInput(BaseModel):
    # Store registrations in uppercase so different casing cannot create duplicates
    registration: Annotated[str, StringConstraints(strip_whitespace=True, to_upper=True, min_length=1, max_length=20)]
    make: Text
    model: Text
    year: int = Field(ge=1886, le=date.today().year + 1)
    mileage_km: int = Field(ge=0)


class Vehicle(VehicleInput):
    id: int


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create the vehicles table on startup if it does not exist yet
    with closing(sqlite3.connect(DATABASE)) as db, db:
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
    yield


app = FastAPI(title="Vehicle Maintenance and Expense Tracker", lifespan=lifespan)


@app.post("/api/vehicles", status_code=201)
def add_vehicle(vehicle: VehicleInput) -> Vehicle:
    values = vehicle.model_dump()
    with closing(sqlite3.connect(DATABASE)) as db, db:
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
    with closing(sqlite3.connect(DATABASE)) as db:
        # Use column names to match each row to the Vehicle fields
        db.row_factory = sqlite3.Row
        return [Vehicle(**dict(row)) for row in db.execute("SELECT * FROM vehicles ORDER BY id")]


@app.put("/api/vehicles/{vehicle_id}")
def update_vehicle(vehicle_id: int, vehicle: VehicleInput) -> Vehicle:
    values = vehicle.model_dump()
    values["id"] = vehicle_id

    try:
        with closing(sqlite3.connect(DATABASE)) as db, db:
            cursor = db.execute("""
                UPDATE vehicles
                SET registration = :registration, make = :make,
                    model = :model, year = :year, mileage_km = :mileage_km
                WHERE id = :id
            """, values)

            # Check if the vehicle ID matched a saved vehicle
            if cursor.rowcount == 0:
                raise HTTPException(404, "Vehicle not found")

    except sqlite3.IntegrityError as error:
        # Another vehicle already has this registration
        if error.sqlite_errorcode == sqlite3.SQLITE_CONSTRAINT_UNIQUE:
            raise HTTPException(
                409, "A vehicle with this registration already exists"
            ) from error
        raise

    return Vehicle(**values)


@app.delete("/api/vehicles/{vehicle_id}")
def delete_vehicle(vehicle_id: int) -> dict[str, str]:
    with closing(sqlite3.connect(DATABASE)) as db, db:
        cursor = db.execute(
            "DELETE FROM vehicles WHERE id = ?",
            (vehicle_id,),
        )

        # SQLite returns zero deleted rows when the ID does not exist
        if cursor.rowcount == 0:
            raise HTTPException(404, "Vehicle not found")

    return {"message": "Vehicle deleted"}