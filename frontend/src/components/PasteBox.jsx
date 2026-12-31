import { useState } from 'react'

const EXAMPLE = 'Build a modern website quickly'

function PasteBox({ onSubmit, loading }) {
  const [text, setText] = useState('')

  return (
    <section className="paste-box">
      <label htmlFor="request">Paste your client's request</label>
      <textarea
        id="request"
        rows={5}
        maxLength={4000}
        value={text}
        onChange={(e) => setText(e.target.value)}
        placeholder="Example: Build a modern website quickly"
      />
      <div className="buttons">
        <button type="button" onClick={() => setText(EXAMPLE)}>
          Try an example
        </button>
        <button
          type="button"
          className="primary"
          disabled={loading || !text.trim()}
          onClick={() => onSubmit(text.trim())}
        >
          {loading ? 'Checking...' : 'Check request'}
        </button>
      </div>
    </section>
  )
}

export default PasteBox
