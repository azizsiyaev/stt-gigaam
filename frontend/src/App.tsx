import { useEffect, useMemo, useState } from 'react'
import { useRecorder } from './hooks/useRecorder'
import { fetchInfo, transcribeFile, type Language, type ServiceInfo, type Transcription } from './services/api'
import './styles.css'

type Tab = 'live' | 'file'

function download(name: string, content: string, type = 'text/plain') {
  const url = URL.createObjectURL(new Blob([content], { type }))
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = name
  anchor.click()
  URL.revokeObjectURL(url)
}

export default function App() {
  const [tab, setTab] = useState<Tab>('live')
  const [language, setLanguage] = useState<Language>('auto')
  const [info, setInfo] = useState<ServiceInfo | null>(null)
  const [serviceError, setServiceError] = useState<string | null>(null)
  const [theme, setTheme] = useState<'dark' | 'light'>('dark')
  const recorder = useRecorder(language)
  const [file, setFile] = useState<File | null>(null)
  const [fileResult, setFileResult] = useState<Transcription | null>(null)
  const [fileBusy, setFileBusy] = useState(false)
  const [fileError, setFileError] = useState<string | null>(null)
  const transcript = useMemo(() => [...recorder.finals, recorder.partial].filter(Boolean).join(' '), [recorder.finals, recorder.partial])

  useEffect(() => {
    fetchInfo().then(setInfo).catch((error: Error) => setServiceError(error.message))
  }, [])
  useEffect(() => { document.documentElement.dataset.theme = theme }, [theme])

  async function submitFile() {
    if (!file) return
    setFileBusy(true)
    setFileError(null)
    try { setFileResult(await transcribeFile(file, language)) }
    catch (error) { setFileError(error instanceof Error ? error.message : 'Transcription failed') }
    finally { setFileBusy(false) }
  }

  return <main className="shell">
    <header>
      <div>
        <p className="eyebrow">SELF-HOSTED · REAL-TIME</p>
        <h1>Multilingual speech console</h1>
      </div>
      <div className="header-actions">
        <span className={`status ${info ? 'online' : ''}`}><i />{info ? 'Service online' : serviceError ?? 'Connecting'}</span>
        <button className="icon" onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')} aria-label="Toggle theme">{theme === 'dark' ? '☀' : '◐'}</button>
      </div>
    </header>

    <section className="model-strip">
      <div><span>MODEL</span><strong>{info?.model.model_id.split('/').at(-1) ?? '—'}</strong></div>
      <div><span>BACKEND</span><strong>{info?.model.backend ?? '—'}</strong></div>
      <div><span>DEVICE</span><strong>{info ? `${info.model.device} · ${info.model.precision}` : '—'}</strong></div>
      <label><span>LANGUAGE</span><select value={language} onChange={(event) => setLanguage(event.target.value as Language)} disabled={recorder.status === 'recording'}><option value="auto">Auto detect</option><option value="ru">Русский</option><option value="uz">O‘zbekcha</option></select></label>
    </section>

    <nav><button className={tab === 'live' ? 'active' : ''} onClick={() => setTab('live')}>Live microphone</button><button className={tab === 'file' ? 'active' : ''} onClick={() => setTab('file')}>Audio file</button></nav>

    {tab === 'live' ? <section className="grid">
      <article className="card recorder">
        <div className="card-title"><div><span>LIVE INPUT</span><h2>Microphone stream</h2></div><span className={`recording-pill ${recorder.status}`}>{recorder.status}</span></div>
        <div className="visualizer"><div className="level" style={{ transform: `scaleX(${Math.max(.02, recorder.level)})` }} /><div className="center-line" /></div>
        <div className="record-actions">
          {recorder.status !== 'recording' ? <button className="primary" disabled={recorder.status === 'connecting' || recorder.status === 'stopping'} onClick={() => void recorder.start()}>● Start recording</button> : <button className="stop" onClick={recorder.stop}>■ Stop & finalize</button>}
          <p>PCM 16-bit · browser sample rate · secure local stream</p>
        </div>
        {recorder.error && <p className="error">{recorder.error}</p>}
      </article>
      <article className="card transcript">
        <div className="card-title"><div><span>TRANSCRIPT</span><h2>Recognition output</h2></div><div className="small-actions"><button onClick={() => void navigator.clipboard.writeText(transcript)}>Copy</button><button onClick={() => download('transcript.txt', transcript)}>Download</button><button onClick={recorder.clear}>Clear</button></div></div>
        <div className="output" aria-live="polite">{recorder.finals.map((text, index) => <p key={`${index}-${text}`}>{text}</p>)}{recorder.partial && <p className="partial">{recorder.partial}</p>}{!transcript && <p className="empty">Your live transcript will appear here. Finalized segments stay solid; the current hypothesis appears muted.</p>}</div>
      </article>
    </section> : <section className="grid">
      <article className="card upload">
        <div className="card-title"><div><span>OFFLINE INPUT</span><h2>Transcribe an audio file</h2></div></div>
        <label className="drop"><input type="file" accept="audio/*,.webm,.m4a" onChange={(event) => { setFile(event.target.files?.[0] ?? null); setFileResult(null) }} /><strong>{file?.name ?? 'Drop or choose an audio file'}</strong><small>WAV, MP3, FLAC, OGG, Opus, M4A or WebM</small></label>
        {file && <audio controls src={URL.createObjectURL(file)} />}
        <button className="primary" disabled={!file || fileBusy} onClick={() => void submitFile()}>{fileBusy ? 'Transcribing…' : 'Transcribe file'}</button>
        {fileError && <p className="error">{fileError}</p>}
      </article>
      <article className="card transcript">
        <div className="card-title"><div><span>RESULT</span><h2>File transcript</h2></div>{fileResult && <div className="small-actions"><button onClick={() => void navigator.clipboard.writeText(fileResult.text)}>Copy</button><button onClick={() => download('transcript.json', JSON.stringify(fileResult, null, 2), 'application/json')}>JSON</button></div>}</div>
        <div className="output">{fileResult ? <p>{fileResult.text}</p> : <p className="empty">Choose an audio file to begin.</p>}</div>
        {fileResult && <dl className="metrics"><div><dt>Language</dt><dd>{fileResult.language ?? 'auto'}</dd></div><div><dt>Audio</dt><dd>{fileResult.audio_duration_seconds.toFixed(2)} s</dd></div><div><dt>Processing</dt><dd>{fileResult.processing_time_ms.toFixed(0)} ms</dd></div><div><dt>RTF</dt><dd>{fileResult.real_time_factor.toFixed(3)}</dd></div></dl>}
      </article>
    </section>}
    <footer>Audio and transcripts remain on your infrastructure. Microphone access requires HTTPS or localhost.</footer>
  </main>
}
