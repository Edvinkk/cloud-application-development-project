from backend.service_reminders import calculate_service_status


# Check that a service more than 1000 km away is upcoming
def test_upcoming_service():
    result = calculate_service_status(185000, 190000)

    assert result["status"] == "Upcoming"
    assert result["remaining_km"] == 5000


# Check that a service within 1000 km is due soon
def test_service_due_soon():
    result = calculate_service_status(189500, 190000)

    assert result["status"] == "Due soon"
    assert result["remaining_km"] == 500


# Check the exact 1000 km boundary
def test_service_due_soon_boundary():
    result = calculate_service_status(189000, 190000)

    assert result["status"] == "Due soon"
    assert result["remaining_km"] == 1000


# Check the mileage just outside the due soon boundary
def test_service_upcoming_boundary():
    result = calculate_service_status(188999, 190000)

    assert result["status"] == "Upcoming"
    assert result["remaining_km"] == 1001


# Check when both mileage values are the same
def test_service_due_now():
    result = calculate_service_status(190000, 190000)

    assert result["status"] == "Due now"
    assert result["remaining_km"] == 0


# Check when the vehicle has passed its service mileage
def test_service_overdue():
    result = calculate_service_status(191000, 190000)

    assert result["status"] == "Overdue"
    assert result["remaining_km"] == -1000


# Check when the vehicle is only 1 km overdue
def test_service_overdue_boundary():
    result = calculate_service_status(190001, 190000)

    assert result["status"] == "Overdue"
    assert result["remaining_km"] == -1


# Check that the correct next service mileage is returned
def test_next_service_mileage():
    result = calculate_service_status(150000, 160000)

    assert result["next_service_km"] == 160000