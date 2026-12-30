import { useState } from 'react'
import PasteBox from './components/PasteBox.jsx'
import Checklist from './components/Checklist.jsx'
import TwoReadings from './components/TwoReadings.jsx'
import Questions from './components/Questions.jsx'
import Brief from './components/Brief.jsx'
import { analyze } from './api.js'
import { SAMPLE_REQUEST, SAMPLE_ITEMS } from './sampleData.js'
import './App.css'

// Updates one requirement using the button the user picked
function applyChoice(item, choice) {
  if (!choice) return item
  if (choice === 'more') return { ...item, status: 'unclear' }
  return { ...item, status: 'confirmed', value: choice, clientChoice: true }
}

function App() {
  const [results, setResults] = useState([])
  const [loading, setLoading] = useState(false)
  const [notice, setNotice] = useState('')
  const [choices, setChoices] = useState({})
  const [editedText, setEditedText] = useState(null)

  const items = results.map((item) => applyChoice(item, choices[item.id]))

  async function handleSubmit(text) {
    setResults([])
    setChoices({})
    setEditedText(null)
    setNotice('')
    setLoading(true)

    try {
      const answer = await analyze(text)
      setResults(answer)
      if (answer.length === 0) setNotice('No requirements were found. Try adding more detail.')
    } catch {
      if (text === SAMPLE_REQUEST) {
        setResults(SAMPLE_ITEMS)
        setNotice('The server is not available, so this is a saved sample answer.')
      } else {
        setNotice('Could not reach the server. Please try again in a minute.')
      }
    }

    setLoading(false)
  }

  function handleChoose(id, choice) {
    setChoices({ ...choices, [id]: choice })
  }

  return (
    <main className="app">
      <h1>Requirement Clarifier</h1>
      <p>Turn a vague client request into a clear brief.</p>
      <PasteBox onSubmit={handleSubmit} loading={loading} />
      <div role="status">
        {loading && (
          <p className="notice">Checking your request. The server may take up to a minute to wake up.</p>
        )}
        {notice && <p className="notice">{notice}</p>}
      </div>
      {items.length > 0 && (
        <>
          <Checklist items={items} />
          <TwoReadings
            items={results}
            choices={choices}
            onChoose={handleChoose}
          />
          <Questions items={items} />
          <Brief
            items={items}
            editedText={editedText}
            onEdit={setEditedText}
          />
        </>
      )}
    </main>
  )
}

export default App