import { useEffect, useState } from 'react'
import AdminEventForm from './AdminEventForm'

const money = paise => new Intl.NumberFormat('en-IN', {
  style: 'currency', currency: 'INR'
}).format(paise / 100)

function AdminPanel({ refreshKey, onEventCreated }) {
  const [summary, setSummary] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [reload, setReload] = useState(0)

  useEffect(() => {
    const controller = new AbortController()

    async function loadSummary() {
      setLoading(true)
      setError('')
      try {
        const response = await fetch('/api/admin/summary', {
          signal: controller.signal,
          cache: 'no-store'
        })
        if (!response.ok) throw new Error('Unable to load admin dashboard')
        setSummary(await response.json())
      } catch (err) {
        if (err.name !== 'AbortError') setError(err.message)
      } finally {
        if (!controller.signal.aborted) setLoading(false)
      }
    }

    loadSummary()
    return () => controller.abort()
  }, [reload, refreshKey])

  return (
    <section className="admin-panel">
      <div className="admin-heading">
        <div>
          <p className="eyebrow">ADMINISTRATION</p>
          <h2>Admin Dashboard</h2>
        </div>
        <button onClick={() => setReload(value => value + 1)} disabled={loading}>Refresh</button>
      </div>
      
      <AdminEventForm onCreated={() => {
        setReload(value => value + 1)
        onEventCreated()
      }} />
      {loading && <p>Loading dashboard...</p>}
      {error && <p className="error-message" role="alert">{error}</p>}

      {summary && !error && (
        <>
          <div className="admin-metrics">
            <div className="metric"><span>Events</span><strong>{summary.total_events}</strong></div>
            <div className="metric"><span>Total seats</span><strong>{summary.total_seats}</strong></div>
            <div className="metric"><span>Confirmed bookings</span><strong>{summary.total_bookings}</strong></div>
            <div className="metric"><span>Mock payment count</span><strong>{summary.total_mock_payments}</strong></div>
            <div className="metric"><span>Mock payment total</span><strong>{money(summary.mock_total_paise)}</strong></div>
          </div>

          <h3>Event performance</h3>
          <div className="admin-table-wrap">
            <table className="admin-table">
              <thead>
                <tr>
                  <th>Event</th>
                  <th>Capacity</th>
                  <th>Booked</th>
                  <th>Occupancy</th>
                  <th>Mock payments</th>
                </tr>
              </thead>
              <tbody>
                {summary.events.map(event => {
                  const occupancy = event.total_seats
                    ? Math.round(event.confirmed_bookings / event.total_seats * 100)
                    : 0

                  return (
                    <tr key={event.id}>
                      <td>{event.name}</td>
                      <td>{event.total_seats}</td>
                      <td>{event.confirmed_bookings}</td>
                      <td><div className="progress-track"><div style={{ width: `${occupancy}%` }} /></div>{occupancy}%</td>
                      <td>{money(event.mock_total_paise)}</td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
          <small>All payment figures are simulated, not real revenue.</small>
        </>
      )}
    </section>
  )
}

export default AdminPanel