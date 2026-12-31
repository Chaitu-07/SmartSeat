import { useEffect, useState } from 'react'

async function fetchSeats(eventId, signal) {
  const response = await fetch(`/api/events/${eventId}/seats`, {
    signal,
    cache: 'no-store'
  })
  if (!response.ok) throw new Error('Unable to load seats')
  return response.json()
}

function SeatPanel({ event, user, busy, setBusy, onBooked }) {
  const [seats, setSeats] = useState([])
  const [selectedId, setSelectedId] = useState(null)
  const [loading, setLoading] = useState(true)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [availabilityError, setAvailabilityError] = useState('')
  const [now, setNow] = useState(Date.now())

  const selected = seats.find(seat => seat.id === selectedId)
  const secondsLeft = selected?.hold_expires_at
    ? Math.max(0, Math.ceil((Date.parse(selected.hold_expires_at) - now) / 1000))
    : 0
  const countdown = `${Math.floor(secondsLeft / 60)}:${String(secondsLeft % 60).padStart(2, '0')}`

  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 1000)
    return () => clearInterval(timer)
  }, [])

  useEffect(() => {
    if (busy) return
    const controller = new AbortController()
    let timer

    async function pollSeats() {
      try {
        const data = await fetchSeats(event.id, controller.signal)
        if (!controller.signal.aborted) {
          setSeats(data)
          setAvailabilityError('')
        }
      } catch {
        if (!controller.signal.aborted) {
          setAvailabilityError('Unable to refresh seats. Retrying...')
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false)
          timer = setTimeout(pollSeats, 3000)
        }
      }
    }

    pollSeats()
    return () => {
      controller.abort()
      clearTimeout(timer)
    }
  }, [event.id, busy, user?.id])

  async function action(type, paymentResult = 'success') {
    if (!user || !selected || selected.booked || busy) return

    setBusy(true)
    setMessage('')
    setError('')

    try {
      const response = await fetch(`/api/events/${event.id}/seats/${selected.id}/${type}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(type === 'book'
          ? { require_hold: true, payment_result: paymentResult }
          : {})
      })
      const data = await response.json().catch(() => ({}))

      if (response.ok) {
        if (type === 'hold') {
          setMessage('Seat reserved. Complete your demo booking before time runs out.')
          setNow(Date.now())
          setSeats(previous => previous.map(seat => seat.id === selected.id
            ? { ...seat, held: true, held_by_me: true, hold_expires_at: data.expires_at }
            : seat))
        } else if (type === 'release') {
          setMessage('Reservation released.')
          setSeats(previous => previous.map(seat => seat.id === selected.id
            ? { ...seat, held: false, held_by_me: false, hold_expires_at: null }
            : seat))
          setSelectedId(null)
        } else {
          setMessage(`Mock payment successful! Booking #${data.booking_id} confirmed for ${data.seat}.`)
          setSeats(previous => previous.map(seat => seat.id === selected.id
            ? { ...seat, booked: true, held: false, held_by_me: false, hold_expires_at: null }
            : seat))
          setSelectedId(null)
          onBooked()
        }
      } else {
        setError(data.error || 'Request failed')
      }

      try {
        setSeats(await fetchSeats(event.id))
        setAvailabilityError('')
      } catch {
        setAvailabilityError('Unable to refresh seats. Retrying...')
      }
    } catch {
      setError('Unable to contact the server. Check your booking history or reservation before retrying.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="seat-panel">
      <h2>{event.name} — Select a seat</h2>
      <div className="stage">STAGE</div>
      <div className="seat-legend">Available · Selected · Reserved · Booked</div>
      <small>Availability updates automatically every 3 seconds.</small>
      {loading && <p>Loading seats...</p>}
      {availabilityError && <p className="error-message">{availabilityError}</p>}

      <div className="seat-grid">
        {seats.map(seat => (
          <button
            key={seat.id}
            className={`seat ${seat.booked ? 'booked' : seat.held_by_me ? 'own-hold' : seat.held ? 'held' : selectedId === seat.id ? 'selected' : 'available'}`}
            disabled={seat.booked || (seat.held && !seat.held_by_me) || busy}
            aria-pressed={selectedId === seat.id}
            onClick={() => {
              setSelectedId(seat.id)
              setMessage('')
              setError('')
            }}
          >
            <strong>{seat.label}</strong>
            <small>{seat.booked ? 'Booked' : seat.held_by_me ? 'Your hold' : seat.held ? 'Reserved' : `₹${seat.price_paise / 100}`}</small>
          </button>
        ))}
      </div>

      {selected?.booked && <p>That seat is no longer available.</p>}
      {selected?.held && !selected.held_by_me && <p>Another customer has reserved this seat.</p>}

      {selected && !selected.booked && (!selected.held || selected.held_by_me) && (
        <div className="booking-summary">
          <p>Selected seat: <strong>{selected.label}</strong> · ₹{selected.price_paise / 100}</p>
          {!user ? (
            <p>Please log in to reserve this seat.</p>
          ) : selected.held_by_me ? (
            <>
              <p className="countdown">Time remaining: {countdown}</p>
              <p>Demo checkout only. No real payment will be collected.</p>
              <div className="checkout-actions">
                <button disabled={busy || secondsLeft === 0} onClick={() => action('book', 'success')}>
                  Simulate payment &amp; book
                </button>
                <button className="secondary" disabled={busy || secondsLeft === 0} onClick={() => action('book', 'failure')}>
                  Simulate payment failure
                </button>
                <button className="secondary" disabled={busy} onClick={() => action('release')}>
                  Release seat
                </button>
              </div>
              {secondsLeft === 0 && <p>Your reservation has expired. Wait for the seat map to update.</p>}
            </>
          ) : (
            <button disabled={busy} onClick={() => action('hold')}>
              {busy ? 'Please wait...' : 'Reserve for 2 minutes'}
            </button>
          )}
        </div>
      )}
      {message && <p className="success-message" role="status">{message}</p>}
      {error && <p className="error-message" role="alert">{error}</p>}
    </section>
  )
}

export default SeatPanel