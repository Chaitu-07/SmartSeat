import { useEffect, useState } from 'react'

function MyBookings({ refreshKey }) {
  const [bookings, setBookings] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    const controller = new AbortController()

    async function loadBookings() {
      setLoading(true)
      setError('')
      try {
        const response = await fetch('/api/bookings/me', {
          signal: controller.signal
        })
        if (!response.ok) throw new Error('Unable to load bookings')
        setBookings(await response.json())
      } catch (err) {
        if (err.name !== 'AbortError') setError(err.message)
      } finally {
        if (!controller.signal.aborted) setLoading(false)
      }
    }

    loadBookings()
    return () => controller.abort()
  }, [refreshKey])

  return (
    <section className="my-bookings">
      <h2>My Bookings</h2>
      {loading && <p>Loading bookings...</p>}
      {error && <p className="error-message">{error}</p>}
      {!loading && !error && bookings.length === 0 && (
        <p>You haven't booked any seats yet.</p>
      )}
      <div className="booking-grid">
        {bookings.map(booking => (
          <article className="ticket-card" key={booking.booking_id}>
            <span className="ticket-status">CONFIRMED · DEMO</span>
            <h3>{booking.event_name}</h3>
            <p>{booking.venue}</p>
            <p>{new Date(booking.starts_at).toLocaleString('en-IN', {
              dateStyle: 'medium', timeStyle: 'short'
            })}</p>
            <div className="ticket-details">
              <strong>Seat {booking.seat}</strong>
              <strong>₹{booking.price_paise / 100}</strong>
            </div>
            <small>Booking #{booking.booking_id}</small>
            {booking.payment_reference ? (
                <p className="ticket-reference">
                    Mock payment: {booking.payment_reference}
                </p>
                ) : <p>Earlier demo booking · No payment record</p>}
          </article>
        ))}
      </div>
    </section>
  )
}

export default MyBookings