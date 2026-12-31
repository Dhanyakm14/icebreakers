import { useState } from 'react'

function SayMore({ item, saving, onAnswer }) {
  const [answer, setAnswer] = useState('')
  const [sent, setSent] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault()
    setSent(await onAnswer(item.id, answer.trim()))
  }

  if (item.clientChoice) return <p>Saved in the client’s own words.</p>

  return (
    <form className="say-more" onSubmit={handleSubmit}>
      <label htmlFor={`answer-${item.id}`}>{item.question}</label>
      <div>
        <input
          id={`answer-${item.id}`}
          value={answer}
          maxLength={300}
          onChange={(e) => {
            setAnswer(e.target.value)
            setSent(false)
          }}
          placeholder="Type the client's answer"
        />
        <button type="submit" disabled={saving || !answer.trim()}>
          Save answer
        </button>
      </div>
      {sent && <p role="alert">Still unclear. Please ask for something exact, such as a date or a number.</p>}
    </form>
  )
}

export default SayMore
