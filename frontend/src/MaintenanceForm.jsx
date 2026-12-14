import { useState } from "react"

export default function MaintenanceForm({
  vehicleId,
  record,
  onSave,
  onCancel,
}) {
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState("")

  // Check if an existing maintenance record is being edited
  const editing = Boolean(record)

  async function handleSubmit(event) {
    event.preventDefault()

    const form = event.currentTarget
    const fields = new FormData(form)

    // Convert the cost from euros to cents before storing it
    const maintenanceData = {
      service_date: fields.get("service_date"),
      description: fields.get("description").trim(),
      mileage_km: Number(fields.get("mileage_km")),
      cost_cents: Math.round(Number(fields.get("cost")) * 100),
    }

    setSaving(true)
    setError("")

    try {
      // Include the record ID when updating an existing record
      const url = editing
        ? `/api/vehicles/${vehicleId}/maintenance/${record.id}`
        : `/api/vehicles/${vehicleId}/maintenance`

      const response = await fetch(url, {
        method: editing ? "PUT" : "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(maintenanceData),
      })

      if (response.status === 422) {
        setError("Please check the maintenance details.")
        return
      }

      if (!response.ok) {
        setError("Could not save the maintenance record.")
        return
      }

      // Clear the form and refresh the service history
      form.reset()
      onSave()
    } catch {
      setError("Could not connect to the backend.")
    } finally {
      setSaving(false)
    }
  }

  return (
    <section>
      <h2>
        {editing ? "Edit maintenance record" : "Add maintenance record"}
      </h2>

      <form onSubmit={handleSubmit}>
        <p>
          <label>
            Service date{" "}
            <input
              type="date"
              name="service_date"
              defaultValue={record?.service_date ?? ""}
              required
            />
          </label>
        </p>

        <p>
          <label>
            Work carried out{" "}
            <input
              type="text"
              name="description"
              defaultValue={record?.description ?? ""}
              maxLength={500}
              required
            />
          </label>
        </p>

        <p>
          <label>
            Mileage (km){" "}
            <input
              type="number"
              name="mileage_km"
              defaultValue={record?.mileage_km ?? ""}
              min={0}
              required
            />
          </label>
        </p>

        <p>
          <label>
            Cost (€){" "}
            <input
              type="number"
              name="cost"
              defaultValue={editing ? record.cost_cents / 100 : ""}
              min={0}
              step="0.01"
              required
            />
          </label>
        </p>

        {error && <p role="alert">{error}</p>}

        <button type="submit" disabled={saving}>
          {saving
            ? "Saving..."
            : editing
              ? "Save changes"
              : "Save maintenance record"}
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