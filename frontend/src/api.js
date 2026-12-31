let csrfToken = null

async function csrf() {
  if (!csrfToken) {
    const response = await fetch('/api/auth/csrf/', { credentials: 'same-origin' })
    if (!response.ok) throw new Error('Could not connect to the AgriVest API. Is Django running?')
    csrfToken = (await response.json()).csrf_token
  }
  return csrfToken
}

export async function api(path, options = {}) {
  const method = options.method || 'GET'
  const headers = { Accept: 'application/json', ...options.headers }
  if (!['GET', 'HEAD', 'OPTIONS'].includes(method)) {
    headers['X-CSRFToken'] = await csrf()
    headers['Content-Type'] = 'application/json'
  }
  let response
  try {
    response = await fetch('/api/' + path.replace(/^\/+/, ''), {
      method, headers, credentials: 'same-origin',
      body: options.body == null ? undefined : JSON.stringify(options.body),
    })
  } catch { throw new Error('Could not connect to the AgriVest API.') }
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    if (response.status === 403 && String(data.error).includes('CSRF')) csrfToken = null
    const error = new Error(data.error || `Request failed (${response.status}).`)
    error.status = response.status
    error.fields = data.fields || {}
    throw error
  }
  if (data.csrf_token) csrfToken = data.csrf_token
  return data
}
