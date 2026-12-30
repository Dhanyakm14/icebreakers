function getDetail(item) {
  if (item.clientChoice) return `Client chose: ${item.value}`
  if (item.quote) return `Client said: “${item.quote}”`
  return 'No quote from the client'
}

function Checklist({ items }) {
  return (
    <section>
      <h2>Requirement checklist</h2>
      <ul className="checklist">
        {items.map((item) => (
          <li key={item.id}>
            <div>
              <strong>{item.label}</strong>
              <p>{getDetail(item)}</p>
            </div>
            <span className={`badge ${item.status}`}>
              {item.clientChoice ? 'Confirmed — Client’s choice' : item.status}
            </span>
          </li>
        ))}
      </ul>
    </section>
  )
}

export default Checklist