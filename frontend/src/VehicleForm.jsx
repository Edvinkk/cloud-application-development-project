import { useState } from "react"

export default function VehicleForm({ vehicle, onSave, onCancel }) {
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState("")

  // Check if an existing vehicle is being edited
  const editing = Boolean(vehicle)

  async function handleSubmit(event) {
    event.preventDefault()

    const form = event.currentTarget
    const fields = new FormData(form)

    // Allow the next service mileage to be left empty
    const nextService = fields.get("next_service_km")

    // Convert the numeric fields before sending them to the backend
    const vehicleData = {
      registration: fields.get("registration").trim(),
      make: fields.get("make").trim(),
      model: fields.get("model").trim(),
      year: Number(fields.get("year")),
      mileage_km: Number(fields.get("mileage_km")),
      next_service_km: nextService === "" ? null : Number(nextService),
    }

    setSaving(true)
    setError("")

    try {
      // Use the vehicle ID when updating an existing vehicle
      const url = editing
        ? `/api/vehicles/${vehicle.id}`
        : "/api/vehicles"

      const response = await fetch(url, {
        method: editing ? "PUT" : "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(vehicleData),
      })

      if (response.status === 409) {
        setError("A vehicle with this registration already exists.")
        return
      }

      if (response.status === 422) {
        setError("Please check the vehicle details.")
        return
      }

      if (!response.ok) {
        setError("Could not save the vehicle.")
        return
      }

      // Pass the saved vehicle back to the main component
      const savedVehicle = await response.json()
      onSave(savedVehicle)

      if (!editing) {
        form.reset()
      }
    } catch {
      setError("Could not connect to the backend.")
    } finally {
      setSaving(false)
    }
  }

  return (
    <section>
      <h2>{editing ? "Edit vehicle" : "Add a vehicle"}</h2>

      <form onSubmit={handleSubmit}>
        <p>
          <label>
            Registration{" "}
            <input
              name="registration"
              defaultValue={vehicle?.registration ?? ""}
              maxLength={20}
              required
            />
          </label>
        </p>

        <p>
          <label>
            Make{" "}
            <input
              name="make"
              defaultValue={vehicle?.make ?? ""}
              maxLength={100}
              required
            />
          </label>
        </p>

        <p>
          <label>
            Model{" "}
            <input
              name="model"
              defaultValue={vehicle?.model ?? ""}
              maxLength={100}
              required
            />
          </label>
        </p>

        <p>
          <label>
            Year{" "}
            <input
              name="year"
              type="number"
              defaultValue={vehicle?.year ?? ""}
              min={1886}
              max={new Date().getFullYear() + 1}
              required
            />
          </label>
        </p>

        <p>
          <label>
            Mileage (km){" "}
            <input
              name="mileage_km"
              type="number"
              defaultValue={vehicle?.mileage_km ?? ""}
              min={0}
              required
            />
          </label>
        </p>

        <p>
          <label>
            Next service (km){" "}
            <input
              name="next_service_km"
              type="number"
              defaultValue={vehicle?.next_service_km ?? ""}
              min={0}
              placeholder="Optional"
            />
          </label>
        </p>

        {error && <p role="alert">{error}</p>}

        <button type="submit" disabled={saving}>
          {saving ? "Saving..." : editing ? "Save changes" : "Save vehicle"}
        </button>

        {editing && (
          <button type="button" onClick={onCancel} disabled={saving}>
            Cancel
          </button>
        )}
      </form>
    </section>
  )
}