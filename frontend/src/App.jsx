import { useState } from 'react'
import PasteBox from './components/PasteBox.jsx'
import Checklist from './components/Checklist.jsx'
import TwoReadings from './components/TwoReadings.jsx'
import Questions from './components/Questions.jsx'
import Brief from './components/Brief.jsx'
import { analyze, getFinalBrief, sayMore, selectReading } from './api.js'
import { SAMPLE_REQUEST, SAMPLE_ITEMS } from './sampleData.js'
import './App.css'

// Updates one requirement using the button the user picked
function applyChoice(item, choice) {
  if (!choice) return item
  if (choice === 'more') {
    return {
      ...item,
      status: 'unclear',
      confirmation_source: null,
      clientChoice: false,
    }
  }
  return {
    ...item,
    status: 'confirmed',
    value: choice,
    confirmation_source: 'client_choice',
    clientChoice: true,
  }
}

function App() {
  const [requestText, setRequestText] = useState('')
  const [analysisId, setAnalysisId] = useState(null)
  const [items, setItems] = useState([])
  const [serverBrief, setServerBrief] = useState(null)
  const [saving, setSaving] = useState(false)
  const [choiceError, setChoiceError] = useState('')
  const [loading, setLoading] = useState(false)
  const [notice, setNotice] = useState('')
  const [choices, setChoices] = useState({})
  const [editedText, setEditedText] = useState(null)

  async function loadFinalBrief(id) {
    if (!id) {
      setServerBrief(null)
      return
    }

    try {
      setServerBrief(await getFinalBrief(id))
    } catch {
      setServerBrief(null)
    }
  }

  async function handleSubmit(text) {
    setRequestText(text)
    setAnalysisId(null)
    setItems([])
    setServerBrief(null)
    setSaving(false)
    setChoiceError('')
    setChoices({})
    setEditedText(null)
    setNotice('')
    setLoading(true)

    try {
      const answer = await analyze(text)
      setAnalysisId(answer.analysisId)
      setItems(answer.items)
      if (answer.items.length === 0) {
        setNotice('No requirements were found. Try adding more detail.')
      }
      await loadFinalBrief(answer.analysisId)
    } catch {
      if (text === SAMPLE_REQUEST) {
        setAnalysisId(null)
        setItems(SAMPLE_ITEMS)
        setNotice('The server is not available, so this is a saved sample answer.')
      } else {
        setNotice('Could not reach the server. Please try again in a minute.')
      }
    } finally {
      setLoading(false)
    }
  }

  async function handleChoose(id, choice) {
    setChoiceError('')

    if (!analysisId) {
      setItems((currentItems) =>
        currentItems.map((item) =>
          item.id === id ? applyChoice(item, choice) : item,
        ),
      )
      setChoices((currentChoices) => ({ ...currentChoices, [id]: choice }))
      return
    }

    setSaving(true)
    try {
      const answer =
        choice === 'more'
          ? await sayMore(analysisId, id, requestText)
          : await selectReading(analysisId, id, choice, requestText)
      const nextAnalysisId = answer.analysisId || analysisId
      setAnalysisId(nextAnalysisId)
      setItems(answer.items)
      setChoices((currentChoices) => ({ ...currentChoices, [id]: choice }))
      await loadFinalBrief(nextAnalysisId)
    } catch (error) {
      setChoiceError(
        error.status === 404
          ? 'The server restarted. Please press "Check request" again.'
          : 'Your choice was not saved. Please try again.',
      )
    } finally {
      setSaving(false)
    }
  }

  return (
    <main className="app">
      <h1>Requirement Clarifier</h1>
      <p>Turn a vague client request into a clear brief.</p>
      <PasteBox onSubmit={handleSubmit} loading={loading || saving} />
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
            items={items}
            choices={choices}
            onChoose={handleChoose}
            saving={saving}
            error={choiceError}
          />
          <Questions items={items} />
          <Brief
            items={items}
            editedText={editedText}
            onEdit={setEditedText}
            serverBrief={serverBrief}
          />
        </>
      )}
    </main>
  )
}

export default App