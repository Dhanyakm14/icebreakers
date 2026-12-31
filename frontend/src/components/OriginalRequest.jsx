// Splits the request so that each quoted part can be highlighted
function getParts(text, items) {
  const lower = text.toLowerCase()
  const marks = items
    .filter((item) => item.quote)
    .map((item) => {
      const start = lower.indexOf(item.quote.toLowerCase())
      // The client's own word was vague, even if they have since picked an answer
      const status = item.clientChoice ? 'unclear' : item.status
      return { start, end: start + item.quote.length, status }
    })
    .filter((mark) => mark.start >= 0)
    .sort((a, b) => a.start - b.start || a.end - b.end)

  const parts = []
  let position = 0
  for (const mark of marks) {
    if (mark.start < position) continue // skip overlapping quotes
    parts.push({ text: text.slice(position, mark.start) })
    parts.push({ text: text.slice(mark.start, mark.end), status: mark.status })
    position = mark.end
  }
  parts.push({ text: text.slice(position) })
  return parts
}

function OriginalRequest({ text, items }) {
  const count = (status) => items.filter((item) => item.status === status).length

  return (
    <section className="original">
      <h2>What the client said</h2>
      <blockquote>
        {getParts(text, items).map((part, index) =>
          part.status ? (
            <mark key={index} className={part.status}>{part.text}</mark>
          ) : (
            <span key={index}>{part.text}</span>
          ),
        )}
      </blockquote>
      <div className="counts">
        <span className="confirmed">{count('confirmed')} confirmed</span>
        <span className="unclear">{count('unclear')} unclear</span>
        <span className="missing">{count('missing')} missing</span>
      </div>
    </section>
  )
}

export default OriginalRequest
