import { useEffect, useState } from 'react'

function AuthPanel({ user, setUser }) {
  const [mode, setMode] = useState('')
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    const controller = new AbortController()
    fetch('/api/auth/me', { signal: controller.signal })
      .then(response => response.ok ? response.json() : null)
      .then(data => setUser(data))
      .catch(() => {})
    return () => controller.abort()
  }, [setUser])

  async function submit(event) {
    event.preventDefault()
    setBusy(true)
    setMessage('')

    try {
      const response = await fetch(`/api/auth/${mode}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name, email, password })
      })
      const data = await response.json()
      if (!response.ok) throw new Error(data.error || 'Request failed')

      if (mode === 'register') {
        setMode('login')
        setMessage('Registration successful. Please log in.')
      } else {
        setUser(data)
        setMode('')
      }
      setPassword('')
    } catch (error) {
      setMessage(error.message)
    } finally {
      setBusy(false)
    }
  }

  async function logout() {
    try {
      const response = await fetch('/api/auth/logout', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: '{}'
      })
      if (!response.ok) throw new Error('Logout failed')
      setUser(null)
      setMessage('')
    } catch (error) {
      setMessage(error.message)
    }
  }

  return (
    <section className="auth-panel">
      {user ? (
        <div className="auth-actions">
          <strong>Welcome, {user.name}!</strong>
          <button onClick={logout}>Logout</button>
        </div>
      ) : (
        <>
          <div className="auth-actions">
            <strong>Your SmartSeat account</strong>
            <div>
              <button onClick={() => { setMode('login'); setMessage(''); setPassword('') }}>Login</button>
              <button className="secondary" onClick={() => { setMode('register'); setMessage(''); setPassword('') }}>Register</button>
            </div>
          </div>
          {mode && (
            <form className="auth-form" onSubmit={submit}>
              <h3>{mode === 'register' ? 'Create account' : 'Sign in'}</h3>
              {mode === 'register' && (
                <label>Name<input value={name} onChange={e => setName(e.target.value)} required minLength={2} maxLength={100} /></label>
              )}
              <label>Email<input type="email" value={email} onChange={e => setEmail(e.target.value)} required /></label>
              <label>Password<input type="password" value={password} onChange={e => setPassword(e.target.value)} required minLength={mode === 'register' ? 12 : 1} maxLength={128} /></label>
              <button type="submit" disabled={busy}>{busy ? 'Please wait...' : mode === 'register' ? 'Register' : 'Login'}</button>
            </form>
          )}
        </>
      )}
      {message && <p role="status">{message}</p>}
    </section>
  )
}

export default AuthPanel