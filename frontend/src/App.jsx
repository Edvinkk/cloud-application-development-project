import { useEffect, useState } from "react"
import VehicleForm from "./VehicleForm"
import MaintenanceForm from "./MaintenanceForm"
import ServiceReminder from "./ServiceReminder"

// Display costs using Irish currency formatting
const euro = new Intl.NumberFormat("en-IE", {
  style: "currency",
  currency: "EUR",
})

async function getData(path, signal) {
  const response = await fetch(path, { signal })

  if (!response.ok) {
    throw new Error("Request failed")
  }

  return response.json()
}

function VehicleHistory({ vehicleId }) {
  const [history, setHistory] = useState(null)
  const [error, setError] = useState("")
  const [editingRecord, setEditingRecord] = useState(null)
  const [historyVersion, setHistoryVersion] = useState(0)
  const [deleting, setDeleting] = useState(false)
  const [deleteError, setDeleteError] = useState("")

  useEffect(() => {
    const controller = new AbortController()

    async function loadHistory() {
      const path = `/api/vehicles/${vehicleId}`

      try {
        // Load the spending total and maintenance records together
        const [spending, records] = await Promise.all([
          getData(`${path}/spending`, controller.signal),
          getData(`${path}/maintenance`, controller.signal),
        ])

        setHistory({
          totalCents: spending.total_spent_cents,
          records,
        })

        setError("")
      } catch {
        if (!controller.signal.aborted) {
          setError("Could not load the service history.")
        }
      }
    }

    loadHistory()

    // Cancel previous requests when switching vehicles or refreshing records
    return () => controller.abort()
  }, [vehicleId, historyVersion])

  function refreshHistory() {
    // Reset the form and reload the latest records from the backend
    setEditingRecord(null)
    setDeleteError("")
    setHistory(null)
    setHistoryVersion((current) => current + 1)
  }

  async function handleDeleteRecord(record) {
    // Confirm which maintenance record is being deleted
    const confirmed = window.confirm(
      `Are you sure you want to delete ${record.description}?`
    )

    if (!confirmed) {
      return
    }

    setDeleting(true)
    setDeleteError("")

    try {
      // Send both IDs so the correct maintenance record is deleted
      const response = await fetch(
        `/api/vehicles/${vehicleId}/maintenance/${record.id}`,
        { method: "DELETE" }
      )

      if (!response.ok) {
        setDeleteError("Could not delete the maintenance record.")
        return
      }

      refreshHistory()
    } catch {
      setDeleteError("Could not connect to the backend.")
    } finally {
      setDeleting(false)
    }
  }

  if (error) {
    return (
      <section>
        <p role="alert">{error}</p>
        <button
          type="button"
          onClick={() => {
            setError("")
            refreshHistory()
          }}
        >
          Try again
        </button>
      </section>
    )
  }

  if (!history) return <p>Loading service history...</p>

  return (
    <section>
      <fieldset disabled={deleting} style={{ border: 0 }}>
        <MaintenanceForm
          key={editingRecord?.id ?? "add"}
          vehicleId={vehicleId}
          record={editingRecord}
          onSave={refreshHistory}
          onCancel={() => setEditingRecord(null)}
        />
      </fieldset>

      <h2>Service history</h2>

      {/* Convert the stored costs from cents to euros */}
      <p>
        Total spent on maintenance and repairs:{" "}
        <strong>{euro.format(history.totalCents / 100)}</strong>
      </p>

      {deleteError && <p role="alert">{deleteError}</p>}

      {history.records.length === 0 ? (
        <p>No maintenance records yet.</p>
      ) : (
        <table>
          <thead>
            <tr>
              <th scope="col">Service date</th>
              <th scope="col">Work carried out</th>
              <th scope="col">Mileage at service</th>
              <th scope="col">Cost</th>
              <th scope="col">Actions</th>
            </tr>
          </thead>

          <tbody>
            {history.records.map((record) => (
              <tr key={record.id}>
                <td>{record.service_date}</td>
                <td>{record.description}</td>
                <td>{record.mileage_km.toLocaleString("en-IE")} km</td>
                <td>{euro.format(record.cost_cents / 100)}</td>

                <td>
                  <button
                    type="button"
                    disabled={deleting || Boolean(editingRecord)}
                    onClick={() => {
                      setEditingRecord(record)
                      setDeleteError("")
                    }}
                  >
                    Edit
                  </button>

                  <button
                    type="button"
                    disabled={deleting || Boolean(editingRecord)}
                    onClick={() => handleDeleteRecord(record)}
                  >
                    Delete
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  )
}

export default function App() {
  const [vehicles, setVehicles] = useState([])
  const [selectedId, setSelectedId] = useState("")
  const [editing, setEditing] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState("")
  const [deleting, setDeleting] = useState(false)
  const [deleteError, setDeleteError] = useState("")

  useEffect(() => {
    const controller = new AbortController()

    async function loadVehicles() {
      try {
        const data = await getData("/api/vehicles", controller.signal)
        setVehicles(data)
        setLoading(false)
      } catch {
        if (!controller.signal.aborted) {
          setError("Could not load vehicles.")
          setLoading(false)
        }
      }
    }

    loadVehicles()
    return () => controller.abort()
  }, [])

  // Match the dropdown selection with the saved vehicle
  const selectedVehicle = vehicles.find(
    (vehicle) => String(vehicle.id) === selectedId
  )

  function handleSave(savedVehicle) {
    if (editing) {
      // Replace the updated vehicle in the list
      setVehicles((current) =>
        current.map((vehicle) =>
          vehicle.id === savedVehicle.id ? savedVehicle : vehicle
        )
      )
    } else {
      // Add the newly created vehicle to the list
      setVehicles((current) => [...current, savedVehicle])
    }

    setSelectedId(String(savedVehicle.id))
    setEditing(false)
    setDeleteError("")
  }

  async function handleDelete() {
    // Ask for confirmation before deleting the vehicle and its service history
    const confirmed = window.confirm(
      `Are you sure you want to delete ${selectedVehicle.registration}? ` +
      "This will also delete all its maintenance records."
    )

    if (!confirmed) {
      return
    }

    setDeleting(true)
    setDeleteError("")

    try {
      // Send the selected vehicle ID to the backend
      const response = await fetch(
        `/api/vehicles/${selectedVehicle.id}`,
        { method: "DELETE" }
      )

      if (!response.ok) {
        setDeleteError("Could not delete the vehicle.")
        return
      }

      // Remove the deleted vehicle from the dropdown
      setVehicles((current) =>
        current.filter((vehicle) => vehicle.id !== selectedVehicle.id)
      )

      // Clear the selection and remove the displayed service history
      setSelectedId((current) =>
        current === String(selectedVehicle.id) ? "" : current
      )
    } catch {
      setDeleteError("Could not connect to the backend.")
    } finally {
      setDeleting(false)
    }
  }

  return (
    <main>
      <h1>Vehicle Maintenance and Expense Tracker</h1>

      {loading && <p>Loading vehicles...</p>}
      {error && <p role="alert">{error}</p>}

      {!loading && !error && (
        <VehicleForm
          key={editing ? selectedId : "add"}
          vehicle={editing ? selectedVehicle : null}
          onSave={handleSave}
          onCancel={() => setEditing(false)}
        />
      )}

      {!loading && !error && vehicles.length === 0 && (
        <p>No vehicles saved yet.</p>
      )}

      {vehicles.length > 0 && (
        <>
          <label htmlFor="vehicle">Select a vehicle </label>

          <select
            id="vehicle"
            value={selectedId}
            disabled={editing || deleting}
            onChange={(event) => {
              setSelectedId(event.target.value)
              setDeleteError("")
            }}
          >
            <option value="">Choose a vehicle</option>

            {vehicles.map((vehicle) => (
              <option key={vehicle.id} value={vehicle.id}>
                {vehicle.registration} — {vehicle.make} {vehicle.model}
              </option>
            ))}
          </select>
        </>
      )}

      {selectedVehicle && (
        <>
          <p>
            Recorded mileage:{" "}
            {selectedVehicle.mileage_km.toLocaleString("en-IE")} km
          </p>

          {!editing && (
            <>
              <button
                type="button"
                onClick={() => setEditing(true)}
                disabled={deleting}
              >
                Edit vehicle
              </button>

              <button
                type="button"
                onClick={handleDelete}
                disabled={deleting}
              >
                {deleting ? "Deleting..." : "Delete vehicle"}
              </button>
            </>
          )}

          {deleteError && <p role="alert">{deleteError}</p>}

          {/* Refresh the reminder when either mileage value changes */}
          <ServiceReminder
            key={`${selectedVehicle.id}-${selectedVehicle.mileage_km}-${selectedVehicle.next_service_km}`}
            vehicleId={selectedVehicle.id}
          />

          <VehicleHistory
            key={selectedVehicle.id}
            vehicleId={selectedVehicle.id}
          />
        </>
      )}
    </main>
  )
}