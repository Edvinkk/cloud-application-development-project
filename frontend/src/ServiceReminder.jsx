import { useEffect, useState } from "react"

export default function ServiceReminder({ vehicleId }) {
  const [reminder, setReminder] = useState(null)
  const [error, setError] = useState("")

  useEffect(() => {
    const controller = new AbortController()

    async function loadReminder() {
      try {
        // Get the service status calculated by the backend
        const response = await fetch(
          `/api/vehicles/${vehicleId}/service-reminder`,
          { signal: controller.signal }
        )

        if (!response.ok) {
          throw new Error("Could not load service reminder")
        }

        const data = await response.json()
        setReminder(data)
      } catch {
        if (!controller.signal.aborted) {
          setError("Could not load service reminder.")
        }
      }
    }

    loadReminder()

    // Cancel the request when switching vehicles
    return () => controller.abort()
  }, [vehicleId])

  // Assign a colour depending on the service status
  const statusColours = {
    "Upcoming": "upcoming",
    "Due soon": "due-soon",
    "Due now": "due-now",
    "Overdue": "overdue",
    "Not set": "not-set",
  }

  return (
    <div className="summary-card">
      <h3>Service status</h3>

      {error && <p role="alert">{error}</p>}

      {!reminder && !error && <p>Loading...</p>}

      {reminder && (
        <>
          <div className={`summary-value ${statusColours[reminder.status]}`}>
            {reminder.status}
          </div>

          {reminder.next_service_km !== null ? (
            <>
              <p>
                Next service at{" "}
                {reminder.next_service_km.toLocaleString("en-IE")} km
              </p>

              {/* Display overdue mileage as a positive number */}
              {reminder.remaining_km < 0 ? (
                <p>
                  {Math.abs(reminder.remaining_km).toLocaleString("en-IE")} km overdue
                </p>
              ) : (
                <p>
                  {reminder.remaining_km.toLocaleString("en-IE")} km remaining
                </p>
              )}
            </>
          ) : (
            <p>Edit vehicle to set a reminder</p>
          )}
        </>
      )}
    </div>
  )
}