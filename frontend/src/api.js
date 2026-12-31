const API_URL = (
  import.meta.env?.VITE_API_URL || 'https://icebreakers-o9b2.onrender.com'
)
  .trim()
  .replace(/\/+$/, '')

export class ApiError extends Error {
  constructor(type, { status, cause } = {}) {
    super('The API request could not be completed.', { cause })
    this.name = 'ApiError'
    this.type = type
    this.status = status
  }
}

export function getAnalyzeErrorMessage(error) {
  if (error?.type === 'network') {
    return 'Could not connect to the server. Check your connection and try again.'
  }
  if (error?.type === 'timeout') {
    return 'The request timed out. The server may be waking up or taking longer than expected. Please try again.'
  }
  if (error?.type === 'malformed-json') {
    return 'The server returned an unreadable response. Please try again.'
  }
  if (error?.type === 'invalid-response') {
    return 'The server returned an incomplete or unexpected response. Please try again.'
  }
  if (error?.type === 'http') {
    if (error.status === 502) {
      return 'The analysis service could not process this request. Please try again shortly.'
    }
    if (error.status === 504) {
      return 'The analysis took too long. Please try again.'
    }
    if (error.status === 500) {
      return 'The server encountered an unexpected error. Please try again shortly.'
    }
    return `The server returned an error (HTTP ${error.status}). Please try again.`
  }
  return 'The request could not be completed. Please try again.'
}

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
  let response
  try {
    response = await fetch(`${API_URL}${path}`, {
      ...options,
      signal: AbortSignal.timeout(90000),
    })
  } catch (error) {
    const type =
      error?.name === 'TimeoutError' || error?.name === 'AbortError'
        ? 'timeout'
        : 'network'
    throw new ApiError(type, { cause: error })
  }

  if (!response.ok) {
    throw new ApiError('http', { status: response.status })
  }

  try {
    return await response.json()
  } catch (error) {
    throw new ApiError('malformed-json', { cause: error })
  }
}

function validateRequirementsResponse(data) {
  if (
    !data ||
    typeof data !== 'object' ||
    Array.isArray(data) ||
    typeof data.analysis_id !== 'string' ||
    !data.analysis_id ||
    !Array.isArray(data.requirements) ||
    data.requirements.some(
      (item) =>
        !item ||
        typeof item !== 'object' ||
        typeof item.id !== 'string' ||
        typeof item.label !== 'string' ||
        typeof item.status !== 'string' ||
        (item.quote !== undefined &&
          item.quote !== null &&
          typeof item.quote !== 'string') ||
        (item.readings !== undefined && !Array.isArray(item.readings)),
    )
  ) {
    throw new ApiError('invalid-response')
  }
}

async function postRequirements(path, body, text) {
  const data = await request(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  validateRequirementsResponse(data)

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
  if (!data || typeof data.brief !== 'string') {
    throw new ApiError('invalid-response')
  }
  return data.brief
}
