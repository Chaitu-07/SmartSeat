import { useState } from 'react'

const emptyForm = {
  name: '', description: '', venue: '', starts_at: '',
  priceA: '750', priceB: '500', priceC: '350'
}

function AdminEventForm({ onCreated }) {
  const [form, setForm] = useState(emptyForm)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  function change(event) {
    const { name, value } = event.target
    setForm(previous => ({ ...previous, [name]: value }))
  }

  async function submit(event) {
    event.preventDefault()
    setBusy(true)
    setMessage('')
    setError('')

    try {
      const response = await fetch('/api/admin/events', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: form.name,
          description: form.description,
          venue: form.venue,
          starts_at: new Date(form.starts_at).toISOString(),
          prices: {
            A: Number(form.priceA),
            B: Number(form.priceB),
            C: Number(form.priceC)
          }
        })
      })
      const data = await response.json().catch(() => ({}))
      if (!response.ok) throw new Error(data.error || 'Unable to create event')
      setMessage(data.message)
      setForm(emptyForm)
      onCreated()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <form className="event-form" onSubmit={submit}>
      <h3>Create an event</h3>
      <div className="event-form-grid">
        <label>Event name<input name="name" value={form.name} onChange={change} required minLength={2} maxLength={150} /></label>
        <label>Venue<input name="venue" value={form.venue} onChange={change} required minLength={2} maxLength={150} /></label>
        <label>Date and time<input name="starts_at" type="datetime-local" value={form.starts_at} onChange={change} required /></label>
        <label>Description<input name="description" value={form.description} onChange={change} maxLength={1000} /></label>
        <label>Row A price (₹)<input name="priceA" type="number" min="1" max="100000" step="1" value={form.priceA} onChange={change} required /></label>
        <label>Row B price (₹)<input name="priceB" type="number" min="1" max="100000" step="1" value={form.priceB} onChange={change} required /></label>
        <label>Row C price (₹)<input name="priceC" type="number" min="1" max="100000" step="1" value={form.priceC} onChange={change} required /></label>
      </div>
      <p>30 seats will be generated: rows A, B and C, with 10 seats each.</p>
      <button type="submit" disabled={busy}>{busy ? 'Creating...' : 'Create event'}</button>
      {message && <p className="success-message" role="status">{message}</p>}
      {error && <p className="error-message" role="alert">{error}</p>}
    </form>
  )
}

export default AdminEventForm