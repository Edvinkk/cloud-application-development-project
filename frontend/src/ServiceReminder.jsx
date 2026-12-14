import { useEffect, useState } from "react"

export default function ServiceReminder({ vehicleId }) {
  const [reminder, setReminder] = useState(null)
  const [error, setError] = useState("")

  useEffect(() => {
    const controller = new AbortController()

    async function loadReminder() {
      try {
        // Get the service reminder calculated by the backend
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

  if (error) return <p role="alert">{error}</p>

  if (!reminder) return <p>Loading service reminder...</p>

  // Check if the user has set a next service mileage
  if (reminder.status === "Not set") {
    return (
      <section>
        <h2>Service reminder</h2>
        <p>No service reminder set.</p>
      </section>
    )
  }

  return (
    <section>
      <h2>Service reminder</h2>

      <p>
        Next service:{" "}
        {reminder.next_service_km.toLocaleString("en-IE")} km
      </p>

      <p>
        Status: <strong>{reminder.status}</strong>
      </p>

      {/* Display overdue mileage as a positive number */}
      {reminder.remaining_km < 0 ? (
        <p>
          Overdue by:{" "}
          {Math.abs(reminder.remaining_km).toLocaleString("en-IE")} km
        </p>
      ) : (
        <p>
          Remaining:{" "}
          {reminder.remaining_km.toLocaleString("en-IE")} km
        </p>
      )}
    </section>
  )
}