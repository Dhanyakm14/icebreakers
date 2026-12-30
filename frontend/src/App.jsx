import { useState } from 'react'
import PasteBox from './components/PasteBox.jsx'
import './App.css'

function App() {
  const [request, setRequest] = useState('')

  return (
    <main className="app">
      <h1>Requirement Clarifier</h1>
      <p>Turn a vague client request into a clear brief.</p>
      <PasteBox onSubmit={setRequest} />
      {request && <p>Request received: “{request}”</p>}
    </main>
  )
}

export default App