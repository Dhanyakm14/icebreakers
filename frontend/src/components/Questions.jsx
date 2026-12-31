import CopyButton from './CopyButton.jsx'

function Questions({ items }) {
  const questions = items
    .filter((item) => item.status !== 'confirmed' && item.question)
    .map((item) => item.question)

  const message = questions.map((q, i) => `${i + 1}. ${q}`).join('\n')

  return (
    <section className="questions">
      <h2>Questions to ask the client</h2>
      {questions.length === 0 ? (
        <p>No questions left.</p>
      ) : (
        <>
          <ol>
            {questions.map((q, index) => (
              <li key={`${index}-${q}`}>{q}</li>
            ))}
          </ol>
          <div className="buttons">
            <CopyButton text={message} label="Copy questions" />
          </div>
        </>
      )}
    </section>
  )
}

export default Questions