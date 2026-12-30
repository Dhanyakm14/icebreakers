import { useState } from 'react'

function CopyButton({ text, label }) {
  const [message, setMessage] = useState('')

  async function handleCopy() {
    try {
      await navigator.clipboard.writeText(text)
      setMessage('Copied!')
    } catch {
      setMessage('Could not copy. Select the text and press Ctrl + C.')
    }
    setTimeout(() => setMessage(''), 3000)
  }

  return (
    <button type="button" className="primary" onClick={handleCopy}>
      {message || label}
    </button>
  )
}

export default CopyButton