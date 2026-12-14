def calculate_service_status(current_mileage: int, next_service: int) -> dict:
    # Calculate how many kilometres are left until the next service
    remaining_km = next_service - current_mileage

    # Determine the service status based on the remaining mileage
    if remaining_km < 0:
        status = "Overdue"
    elif remaining_km == 0:
        status = "Due now"
    elif remaining_km <= 1000:
        status = "Due soon"
    else:
        status = "Upcoming"

    return {
        "next_service_km": next_service,
        "remaining_km": remaining_km,
        "status": status
    }