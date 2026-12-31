const API_URL = (
  import.meta.env.VITE_API_URL || 'https://icebreakers-o9b2.onrender.com'
)
  .trim()
  .replace(/\/+$/, '')

// A point stays Confirmed only if its quote is really in the request
function checkItem(item, text) {
  const status = item.status.toLowerCase()
  const hasQuote =
    item.quote && text.toLowerCase().includes(item.quote.toLowerCase())
  const clientChoice = item.confirmation_source === 'client_choice'

  return {
    ...item,
    status: clientChoice
      ? 'confirmed'
      : status === 'confirmed' && !hasQuote
        ? 'unclear'
        : status,
    quote: hasQuote ? item.quote : null,
    readings: item.readings || [],
    ...(clientChoice && { clientChoice: true }),
  }
}

async function request(path, options = {}) {
  const response = await fetch(`${API_URL}${path}`, {
    ...options,
    signal: AbortSignal.timeout(90000),
  })
  if (!response.ok) {
    const error = new Error(`The backend returned status ${response.status}`)
    error.status = response.status
    throw error
  }
  return response.json()
}

async function postRequirements(path, body, text) {
  const data = await request(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })

  return {
    analysisId: data.analysis_id,
    items: data.requirements.map((item) => checkItem(item, text)),
  }
}

export async function analyze(text) {
  return postRequirements('/analyze', { text }, text)
}

export async function selectReading(
  analysisId,
  requirementId,
  selectedReading,
  text,
) {
  return postRequirements(
    '/select-reading',
    {
      analysis_id: analysisId,
      requirement_id: requirementId,
      selected_reading: selectedReading,
    },
    text,
  )
}

export async function sayMore(analysisId, requirementId, answer, text) {
  return postRequirements(
    '/say-more',
    {
      analysis_id: analysisId,
      requirement_id: requirementId,
      answer,
    },
    text,
  )
}

export async function getFinalBrief(analysisId) {
  const data = await request(`/final-brief/${encodeURIComponent(analysisId)}`)
  return data.brief
}
