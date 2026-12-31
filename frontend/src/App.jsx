import { useState } from 'react'
import PasteBox from './components/PasteBox.jsx'
import OriginalRequest from './components/OriginalRequest.jsx'
import Checklist from './components/Checklist.jsx'
import TwoReadings from './components/TwoReadings.jsx'
import Questions from './components/Questions.jsx'
import Brief from './components/Brief.jsx'
import {
  analyze,
  getAnalyzeErrorMessage,
  getFinalBrief,
  sayMore,
  selectReading,
} from './api.js'
import { SAMPLE_REQUEST, SAMPLE_ITEMS } from './sampleData.js'
import './App.css'

// Updates one requirement using the button the user picked
function applyChoice(item, choice) {
  if (!choice) return item
  if (choice === 'more') {
    return {
      ...item,
      status: 'unclear',
      value: null,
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

// Used only for the saved sample. The backend checks real answers.
const VAGUE = /\b(quickly|quick|soon|asap|modern|simple|affordable|cheap|attractive|nice|professional)\b/i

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
    } catch (error) {
      if (text === SAMPLE_REQUEST) {
        setAnalysisId(null)
        setItems(SAMPLE_ITEMS)
        setNotice(
          `Showing the saved sample answer. ${getAnalyzeErrorMessage(error)}`,
        )
      } else {
        setNotice(getAnalyzeErrorMessage(error))
      }
    } finally {
      setLoading(false)
    }
  }

  // typed is what the client typed after pressing "Say more".
  // Returns true if that answer is still unclear.
  async function handleChoose(id, choice, typed = '') {
    setChoiceError('')

    if (!analysisId) {
      const clearAnswer = typed && !VAGUE.test(typed) ? typed : ''
      setItems((currentItems) =>
        currentItems.map((item) =>
          item.id === id ? applyChoice(item, clearAnswer || choice) : item,
        ),
      )
      setChoices((currentChoices) => ({ ...currentChoices, [id]: choice }))
      return Boolean(typed) && !clearAnswer
    }

    setSaving(true)
    try {
      const answer =
        choice === 'more'
          ? await sayMore(analysisId, id, typed, requestText)
          : await selectReading(analysisId, id, choice, requestText)
      const nextAnalysisId = answer.analysisId || analysisId
      setAnalysisId(nextAnalysisId)
      setItems(answer.items)
      setChoices((currentChoices) => ({ ...currentChoices, [id]: choice }))
      await loadFinalBrief(nextAnalysisId)
      const updated = answer.items.find((item) => item.id === id)
      return Boolean(typed) && updated?.status === 'unclear'
    } catch (error) {
      setChoiceError(
        error.status === 404
          ? 'The server restarted. Please press "Check request" again.'
          : 'Your choice was not saved. Please try again.',
      )
      return false
    } finally {
      setSaving(false)
    }
  }

  return (
    <main className="app">
      <h1>BriefReady</h1>
      <p>Find out what your client really wants, before you start the work.</p>
      <PasteBox onSubmit={handleSubmit} loading={loading || saving} />
      <div role="status">
        {loading && (
          <p className="notice">Checking your request. The server may take up to a minute to wake up.</p>
        )}
        {notice && <p className="notice">{notice}</p>}
      </div>
      {items.length > 0 && (
        <>
          <OriginalRequest text={requestText} items={items} />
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
      <footer>
        <p>Your request is sent to Google Gemini to be read. Please remove private details first.</p>
        <p>BriefReady can miss things. Check every point before you send the brief.</p>
        <p>Made by team Icebreakers.</p>
      </footer>
    </main>
  )
}

export default App
