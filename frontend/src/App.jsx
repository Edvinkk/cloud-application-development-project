import { useEffect, useState } from "react"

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

  useEffect(() => {
    const controller = new AbortController()

    async function loadHistory() {
      const path = `/api/vehicles/${vehicleId}`

      try {
        // Load the total and service records for the selected vehicle together
        const [spending, records] = await Promise.all([
          getData(`${path}/spending`, controller.signal),
          getData(`${path}/maintenance`, controller.signal),
        ])

        setHistory({ totalCents: spending.total_spent_cents, records })
      } catch {
        if (!controller.signal.aborted) {
          setError("Could not load the service history. Try refreshing the page.")
        }
      }
    }

    loadHistory()

    // Cancel the requests if the user switches vehicles
    return () => controller.abort()
  }, [vehicleId])

  if (error) return <p role="alert">{error}</p>
  if (!history) return <p>Loading service history...</p>

  return (
    <section>
      <h2>Service history</h2>

      {/* Costs are stored in cents and displayed in euros */}
      <p>
        Total spent on maintenance and repairs:{" "}
        <strong>{euro.format(history.totalCents / 100)}</strong>
      </p>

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
            </tr>
          </thead>
          <tbody>
            {history.records.map((record) => (
              <tr key={record.id}>
                <td>{record.service_date}</td>
                <td>{record.description}</td>
                <td>{record.mileage_km.toLocaleString("en-IE")} km</td>
                <td>{euro.format(record.cost_cents / 100)}</td>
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
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState("")

  useEffect(() => {
    const controller = new AbortController()

    async function loadVehicles() {
      try {
        const data = await getData("/api/vehicles", controller.signal)
        setVehicles(data)
        setLoading(false)
      } catch {
        if (!controller.signal.aborted) {
          setError("Could not load vehicles. Check that the backend is running.")
          setLoading(false)
        }
      }
    }

    loadVehicles()
    return () => controller.abort()
  }, [])

  // Dropdown values are strings and the API returns numeric IDs
  const selectedVehicle = vehicles.find(
    (vehicle) => String(vehicle.id) === selectedId
  )

  return (
    <main>
      <h1>Vehicle Maintenance and Expense Tracker</h1>

      {loading && <p>Loading vehicles...</p>}
      {error && <p role="alert">{error}</p>}

      {!loading && !error && vehicles.length === 0 && (
        <p>No vehicles saved yet.</p>
      )}

      {vehicles.length > 0 && (
        <>
          <label htmlFor="vehicle">Select a vehicle </label>
          <select
            id="vehicle"
            value={selectedId}
            onChange={(event) => setSelectedId(event.target.value)}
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
          <p>Recorded mileage: {selectedVehicle.mileage_km.toLocaleString("en-IE")} km</p>
          <VehicleHistory key={selectedVehicle.id} vehicleId={selectedVehicle.id} />
        </>
      )}
    </main>
  )
}