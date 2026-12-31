import { useEffect, useState } from 'react'
import AuthPanel from './AuthPanel'
import SeatPanel from './SeatPanel'
import MyBookings from './MyBookings'
import AdminPanel from './AdminPanel'

function App() {
  const [events, setEvents] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [user, setUser] = useState(null)
  const [selectedEvent, setSelectedEvent] = useState(null)
  const [bookingBusy, setBookingBusy] = useState(false)
  const [bookingVersion, setBookingVersion] = useState(0)
  const [eventVersion, setEventVersion] = useState(0)

  useEffect(() => {
    const controller = new AbortController()

    async function loadEvents() {
      setLoading(true)
      setError('')

      try {
        const response = await fetch('/api/events', {
          signal: controller.signal,
          cache: 'no-store'
        })
        if (!response.ok) throw new Error('Unable to load events')
        setEvents(await response.json())
      } catch (err) {
        if (err.name !== 'AbortError') setError(err.message)
      } finally {
        if (!controller.signal.aborted) setLoading(false)
      }
    }

    loadEvents()
    return () => controller.abort()
  }, [eventVersion])

  return (
    <>
      <header className="header">
        <strong className="brand">SmartSeat<span>.</span></strong>
        <span className="nav-label">Explore events</span>
      </header>

      <main className="container">
        <section className="hero">
          <p className="eyebrow">YOUR NEXT EXPERIENCE</p>
          <h1>Great events.<br />Better seats.</h1>
          <p>Discover live experiences and find your perfect seat.</p>
        </section>

        <AuthPanel user={user} setUser={setUser} />

        {user?.role === 'admin' && (
          <AdminPanel
            key={user.id}
            refreshKey={bookingVersion}
            onEventCreated={() => setEventVersion(v => v + 1)}
          />
        )}

        <h2>Upcoming events</h2>
        {loading && <p>Loading events...</p>}
        {error && <p className="error-message" role="alert">{error}</p>}
        {!loading && !error && events.length === 0 && (
          <p>No events found.</p>
        )}

        <div className="event-grid">
          {events.map(event => (
            <article className="event-card" key={event.id}>
              <div className="card-top">LIVE EVENT</div>
              <div className="card-body">
                <h3>{event.name}</h3>
                <p>{event.description}</p>
                <p className="event-meta">{event.venue}</p>
                <p className="event-meta">
                  {new Date(event.starts_at).toLocaleString('en-IN', {
                    dateStyle: 'medium', timeStyle: 'short'
                  })}
                </p>
                <button
                  disabled={bookingBusy}
                  onClick={() => setSelectedEvent(event)}
                >
                  View seats
                </button>
              </div>
            </article>
          ))}
        </div>

        {selectedEvent && (
          <SeatPanel
            key={selectedEvent.id}
            event={selectedEvent}
            user={user}
            busy={bookingBusy}
            setBusy={setBookingBusy}
            onBooked={() => setBookingVersion(v => v + 1)}
          />
        )}

        {user && (
          <MyBookings key={user.id} refreshKey={bookingVersion} />
        )}
      </main>
    </>
  )
}

export default App