from uuid import uuid4
from playwright.sync_api import Page, expect
import pytest


URL = "http://localhost:5173"


# Check that the application loads successfully
def test_homepage_loads(page: Page):
    page.goto(URL)

    expect(page.get_by_role(
        "heading",
        name="Vehicle Maintenance and Expense Tracker"
    )).to_be_visible()


# Check that the vehicle form is displayed
def test_vehicle_form(page: Page):
    page.goto(URL)

    expect(page.get_by_label("Registration")).to_be_visible()
    expect(page.get_by_label("Make", exact=True)).to_be_visible()
    expect(page.get_by_label("Model", exact=True)).to_be_visible()
    expect(page.get_by_label("Year", exact=True)).to_be_visible()
    expect(page.get_by_role("button", name="Save vehicle")).to_be_visible()


# Check that required fields prevent an empty submission
def test_empty_vehicle_form(page: Page):
    page.goto(URL)

    page.get_by_role("button", name="Save vehicle").click()

    registration = page.get_by_label("Registration")

    assert registration.evaluate(
        "(input) => input.validity.valueMissing"
    )


# Check that a vehicle can be added and deleted through the frontend
def test_add_and_delete_vehicle(page: Page):
    page.goto(URL)

    # Generate a unique registration each time the test runs
    registration = "TEST-" + uuid4().hex[:8].upper()

    page.get_by_label("Registration").fill(registration)
    page.get_by_label("Make", exact=True).fill("BMW")
    page.get_by_label("Model", exact=True).fill("118i")
    page.get_by_label("Year", exact=True).fill("2015")
    page.get_by_label("Mileage (km)", exact=True).fill("185000")
    page.get_by_label("Next service (km)").fill("190000")

    page.get_by_role("button", name="Save vehicle").click()

    # Check that the new vehicle is selected
    selected = page.locator("#vehicle option:checked")
    expect(selected).to_contain_text(registration)

    # Check that the dashboard displays the correct information
    expect(page.get_by_text("185,000 km", exact=True)).to_be_visible()
    expect(page.get_by_text("Upcoming", exact=True)).to_be_visible()
    expect(page.get_by_text("5,000 km remaining")).to_be_visible()
    expect(page.get_by_text("€0.00", exact=True)).to_be_visible()

    # Accept the confirmation popup and delete the test vehicle
    page.once("dialog", lambda dialog: dialog.accept())
    page.get_by_role("button", name="Delete vehicle").click()

    # Check that the vehicle was removed from the dropdown
    expect(
        page.locator("#vehicle option").filter(has_text=registration)
    ).to_have_count(0)

# Create a temporary vehicle for each test
@pytest.fixture
def test_vehicle(page: Page):
    registration = "TEST-" + uuid4().hex[:8].upper()

    response = page.request.post(
        f"{URL}/api/vehicles",
        data={
            "registration": registration,
            "make": "BMW",
            "model": "118i",
            "year": 2015,
            "mileage_km": 185000,
            "next_service_km": 190000
        }
    )

    assert response.status == 201
    vehicle_id = response.json()["id"]

    try:
        page.goto(URL)
        page.locator("#vehicle").select_option(str(vehicle_id))

        yield vehicle_id

    finally:
        # Remove the temporary vehicle and its maintenance records
        page.request.delete(f"{URL}/api/vehicles/{vehicle_id}")


# Check that vehicle mileage can be updated
def test_edit_vehicle(page: Page, test_vehicle):
    page.get_by_role("button", name="Edit vehicle").click()

    page.get_by_label("Mileage (km)", exact=True).first.fill("189500")
    page.get_by_role("button", name="Save changes").click()

    expect(page.get_by_text("189,500 km", exact=True)).to_be_visible()
    expect(page.get_by_text("Due soon", exact=True)).to_be_visible()
    expect(page.get_by_text("500 km remaining")).to_be_visible()


# Check that cancelling an edit keeps the original mileage
def test_cancel_vehicle_edit(page: Page, test_vehicle):
    page.get_by_role("button", name="Edit vehicle").click()

    page.get_by_label("Mileage (km)", exact=True).first.fill("195000")
    page.get_by_role("button", name="Cancel").click()

    expect(page.get_by_text("185,000 km", exact=True)).to_be_visible()


# Check that an overdue service appears on the dashboard
def test_overdue_service(page: Page, test_vehicle):
    page.get_by_role("button", name="Edit vehicle").click()

    page.get_by_label("Mileage (km)", exact=True).first.fill("191000")
    page.get_by_role("button", name="Save changes").click()

    expect(page.get_by_text("Overdue", exact=True)).to_be_visible()
    expect(page.get_by_text("1,000 km overdue")).to_be_visible()


# Enter a maintenance record through the frontend
def add_maintenance_record(page: Page):
    page.get_by_label("Service date").fill("2026-12-10")
    page.get_by_label("Work carried out").fill("Oil and filter change")
    page.get_by_label("Mileage (km)", exact=True).last.fill("180000")
    page.get_by_label("Cost (€)").fill("120.50")

    page.get_by_role("button", name="Save maintenance record").click()

    expect(page.get_by_text("Oil and filter change")).to_be_visible()


# Check that a maintenance record appears in the service history
def test_add_maintenance(page: Page, test_vehicle):
    add_maintenance_record(page)

    expect(page.locator("tbody")).to_contain_text("Oil and filter change")
    expect(page.locator("tbody")).to_contain_text("€120.50")
    expect(page.locator(".spending")).to_have_text("€120.50")


# Check that editing a maintenance cost updates the dashboard
def test_edit_maintenance(page: Page, test_vehicle):
    add_maintenance_record(page)

    page.get_by_role("button", name="Edit", exact=True).click()

    page.get_by_label("Cost (€)").fill("150")
    page.get_by_role("button", name="Save changes").click()

    expect(page.locator("tbody")).to_contain_text("€150.00")
    expect(page.locator(".spending")).to_have_text("€150.00")


# Check that deleting a record updates the history and spending total
def test_delete_maintenance(page: Page, test_vehicle):
    add_maintenance_record(page)

    page.once("dialog", lambda dialog: dialog.accept())
    page.get_by_role("button", name="Delete", exact=True).click()

    expect(page.get_by_text("No maintenance records yet.")).to_be_visible()
    expect(page.locator(".spending")).to_have_text("€0.00")