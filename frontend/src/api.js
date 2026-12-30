const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'

// A point stays Confirmed only if its quote is really in the request
function checkItem(item, text) {
  const status = item.status.toLowerCase()
  const hasQuote =
    item.quote && text.toLowerCase().includes(item.quote.toLowerCase())

  return {
    ...item,
    status: status === 'confirmed' && !hasQuote ? 'unclear' : status,
    quote: hasQuote ? item.quote : null,
    readings: item.readings || [],
  }
}

export async function analyze(text) {
  const response = await fetch(`${API_URL}/analyze`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text }),
    signal: AbortSignal.timeout(90000), // wait up to 90 seconds
  })
  if (!response.ok) throw new Error('The backend returned an error')

  const data = await response.json()
  return data.requirements.map((item) => checkItem(item, text))
}