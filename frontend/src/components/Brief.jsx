import CopyButton from './CopyButton.jsx'

// Only confirmed answers go in. Everything else is "To be confirmed".
function makeBrief(items) {
  const lines = items.map((item) => {
    const answer = item.status === 'confirmed' && (item.value || item.quote)
    return `${item.label}: ${answer || 'To be confirmed'}`
  })
  return ['PROJECT BRIEF', '', ...lines].join('\n')
}

function Brief({ items, editedText, onEdit, serverBrief }) {
  const isEdited = editedText !== null
  const text = isEdited ? editedText : serverBrief ?? makeBrief(items)

  return (
    <section className="brief">
      <h2>Final brief</h2>
      <span className={`badge ${isEdited ? 'unclear' : 'confirmed'}`}>
        {isEdited ? 'Edited by you' : 'Verified'}
      </span>
      <textarea
        aria-label="Final brief"
        rows={Math.max(items.length + 4, text.split('\n').length + 2)}
        value={text}
        onChange={(e) => onEdit(e.target.value)}
      />
      {isEdited && <p>Your edits are kept. New choices above will not change this text.</p>}
      <div className="buttons">
        <CopyButton text={text} label="Copy brief" />
        {isEdited && (
          <button type="button" onClick={() => onEdit(null)}>
            Remove my edits
          </button>
        )}
      </div>
    </section>
  )
}

export default Brief