import { useCallback, useRef, useState } from 'react'
import type { Language } from '../services/api'
import { websocketUrl } from '../services/api'

type Status = 'idle' | 'connecting' | 'recording' | 'stopping' | 'error'

interface ServerEvent {
  type: string
  text?: string
  error?: { message: string }
}

export function useRecorder(language: Language) {
  const [status, setStatus] = useState<Status>('idle')
  const [partial, setPartial] = useState('')
  const [finals, setFinals] = useState<string[]>([])
  const [error, setError] = useState<string | null>(null)
  const [level, setLevel] = useState(0)
  const [startedAt, setStartedAt] = useState<number | null>(null)
  const ws = useRef<WebSocket | null>(null)
  const media = useRef<MediaStream | null>(null)
  const context = useRef<AudioContext | null>(null)

  const cleanup = useCallback(async () => {
    media.current?.getTracks().forEach((track) => track.stop())
    media.current = null
    await context.current?.close().catch(() => undefined)
    context.current = null
    ws.current = null
    setStartedAt(null)
  }, [])

  const start = useCallback(async (deviceId?: string) => {
    setError(null)
    setStatus('connecting')
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: deviceId ? { deviceId: { exact: deviceId }, channelCount: 1 } : { channelCount: 1 },
      })
      media.current = stream
      const audioContext = new AudioContext()
      context.current = audioContext
      await audioContext.audioWorklet.addModule('/pcm-worklet.js')
      const socket = new WebSocket(websocketUrl())
      socket.binaryType = 'arraybuffer'
      ws.current = socket
      socket.onopen = () => socket.send(JSON.stringify({
        type: 'start',
        config: {
          language,
          sample_rate: audioContext.sampleRate,
          encoding: 'pcm_s16le',
          channels: 1,
          enable_partial_results: true,
          enable_vad: true,
          future_context_ms: 320,
        },
      }))
      socket.onmessage = (message) => {
        const event = JSON.parse(message.data as string) as ServerEvent
        if (event.type === 'session.started') {
          setStatus('recording')
          setStartedAt(performance.now())
        } else if (event.type === 'transcript.partial') {
          setPartial(event.text ?? '')
        } else if (event.type === 'transcript.final') {
          const finalText = event.text
          if (finalText) setFinals((current) => [...current, finalText])
          setPartial('')
        } else if (event.type === 'session.completed') {
          setStatus('idle')
          void cleanup()
        } else if (event.type === 'session.error') {
          setError(event.error?.message ?? 'Streaming failed')
          setStatus('error')
          void cleanup()
        }
      }
      socket.onerror = () => {
        setError('WebSocket connection failed')
        setStatus('error')
        void cleanup()
      }
      const source = audioContext.createMediaStreamSource(stream)
      const analyser = audioContext.createAnalyser()
      const worklet = new AudioWorkletNode(audioContext, 'pcm-processor')
      const silent = audioContext.createGain()
      silent.gain.value = 0
      worklet.port.onmessage = ({ data }: MessageEvent<ArrayBuffer>) => {
        if (socket.readyState === WebSocket.OPEN && status !== 'stopping') socket.send(data)
        const values = new Int16Array(data)
        let sum = 0
        for (const value of values) sum += Math.abs(value)
        setLevel(Math.min(1, sum / Math.max(1, values.length) / 6000))
      }
      source.connect(analyser).connect(worklet).connect(silent).connect(audioContext.destination)
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Microphone access failed')
      setStatus('error')
      await cleanup()
    }
  }, [cleanup, language, status])

  const stop = useCallback(() => {
    setStatus('stopping')
    if (ws.current?.readyState === WebSocket.OPEN) ws.current.send(JSON.stringify({ type: 'stop' }))
    media.current?.getTracks().forEach((track) => track.stop())
  }, [])

  const clear = useCallback(() => {
    setFinals([])
    setPartial('')
  }, [])

  return { status, partial, finals, error, level, startedAt, start, stop, clear }
}
