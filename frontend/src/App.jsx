import { useState } from 'react'
import PasteBox from './components/PasteBox.jsx'
import Checklist from './components/Checklist.jsx'
import TwoReadings from './components/TwoReadings.jsx'
import { SAMPLE_REQUEST, SAMPLE_ITEMS } from './sampleData.js'
import './App.css'

// Updates one requirement using the button the user picked
function applyChoice(item, choice) {
  if (!choice) return item
  if (choice === 'more') return { ...item, status: 'unclear' }
  return { ...item, status: 'confirmed', value: choice, clientChoice: true }
}

function App() {
  const [request, setRequest] = useState('')
  const [choices, setChoices] = useState({})

  const items = SAMPLE_ITEMS.map((item) => applyChoice(item, choices[item.id]))

  function handleSubmit(text) {
    setRequest(text)
    setChoices({})
  }

  function handleChoose(id, choice) {
    setChoices({ ...choices, [id]: choice })
  }

  return (
    <main className="app">
      <h1>Requirement Clarifier</h1>
      <p>Turn a vague client request into a clear brief.</p>
      <PasteBox onSubmit={handleSubmit} />
      {request === SAMPLE_REQUEST && (
        <>
          <Checklist items={items} />
          <TwoReadings
            items={SAMPLE_ITEMS}
            choices={choices}
            onChoose={handleChoose}
          />
        </>
      )}
      {request && request !== SAMPLE_REQUEST && (
        <p>Only the example works until the backend is connected.</p>
      )}
    </main>
  )
}

export default App