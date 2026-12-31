function TwoReadings({ items, choices, onChoose, saving, error }) {
  const open = items
    .filter(
      (item) =>
        item.readings.length === 2 &&
        (item.status !== 'confirmed' || item.clientChoice === true),
    )
    .slice(0, 4)

  if (open.length === 0) return null

  return (
    <section>
      <h2>Two readings</h2>
      <p>Pick what the client means, or choose “Say more”.</p>
      {error && <p role="alert">{error}</p>}
      {open.map((item) => {
        const [first, second] = item.readings
        const options = [
          { value: first, text: `A. ${first}` },
          { value: second, text: `B. ${second}` },
          { value: 'more', text: 'Say more' },
        ]

        return (
          <div className="reading" key={item.id}>
            <h3>{item.label}</h3>
            <div className="options">
              {options.map((option) => (
                <button
                  type="button"
                  key={option.value}
                  className={
                    choices[item.id] === option.value ||
                    (option.value !== 'more' &&
                      item.clientChoice &&
                      item.value === option.value)
                      ? 'chosen'
                      : ''
                  }
                  aria-pressed={
                    choices[item.id] === option.value ||
                    (option.value !== 'more' &&
                      item.clientChoice &&
                      item.value === option.value)
                  }
                  disabled={saving}
                  onClick={() => onChoose(item.id, option.value)}
                >
                  {option.text}
                </button>
              ))}
            </div>
            {choices[item.id] === 'more' && (
              <p>Ask the client: {item.question}</p>
            )}
          </div>
        )
      })}
    </section>
  )
}

export default TwoReadings