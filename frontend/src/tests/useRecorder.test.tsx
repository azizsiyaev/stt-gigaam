import { act, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { useRecorder } from '../hooks/useRecorder'

class ChainNode {
  connect() { return this }
}

class WorkletNode extends ChainNode {
  port: { onmessage: ((message: MessageEvent<ArrayBuffer>) => void) | null } = { onmessage: null }
}

class ContextStub {
  sampleRate = 48000
  audioWorklet = { addModule: vi.fn(async () => undefined) }
  destination = new ChainNode()
  createMediaStreamSource() { return new ChainNode() }
  createAnalyser() { return new ChainNode() }
  createGain() { return Object.assign(new ChainNode(), { gain: { value: 1 } }) }
  close = vi.fn(async () => undefined)
}

class SocketStub {
  static OPEN = 1
  static instances: SocketStub[] = []
  readyState = 1
  sent: unknown[] = []
  onopen: (() => void) | null = null
  onmessage: ((message: MessageEvent<string>) => void) | null = null
  onerror: (() => void) | null = null
  binaryType = ''
  constructor() { SocketStub.instances.push(this) }
  send(value: unknown) { this.sent.push(value) }
}

const track = { stop: vi.fn() }
const stream = { getTracks: () => [track] }

beforeEach(() => {
  SocketStub.instances = []
  vi.stubGlobal('WebSocket', SocketStub)
  vi.stubGlobal('AudioContext', ContextStub)
  vi.stubGlobal('AudioWorkletNode', WorkletNode)
  Object.defineProperty(navigator, 'mediaDevices', {
    configurable: true,
    value: { getUserMedia: vi.fn(async () => stream) },
  })
})

afterEach(() => vi.unstubAllGlobals())

test('streams microphone data and handles transcript lifecycle', async () => {
  const { result } = renderHook(() => useRecorder('ru'))
  await act(async () => result.current.start())
  const socket = SocketStub.instances[0]
  act(() => socket.onopen?.())
  expect(String(socket.sent[0])).toContain('"language":"ru"')
  act(() => socket.onmessage?.({ data: JSON.stringify({ type: 'session.started' }) } as MessageEvent<string>))
  expect(result.current.status).toBe('recording')
  act(() => socket.onmessage?.({ data: JSON.stringify({ type: 'transcript.partial', text: 'pri' }) } as MessageEvent<string>))
  expect(result.current.partial).toBe('pri')
  act(() => socket.onmessage?.({ data: JSON.stringify({ type: 'transcript.final', text: 'final' }) } as MessageEvent<string>))
  expect(result.current.finals).toEqual(['final'])
  act(() => result.current.stop())
  expect(String(socket.sent.at(-1))).toContain('stop')
  act(() => result.current.clear())
  expect(result.current.finals).toEqual([])
})

test('surfaces microphone and server errors', async () => {
  Object.defineProperty(navigator, 'mediaDevices', {
    configurable: true,
    value: { getUserMedia: vi.fn(async () => { throw new Error('denied') }) },
  })
  const failed = renderHook(() => useRecorder('auto'))
  await act(async () => failed.result.current.start())
  expect(failed.result.current.error).toBe('denied')

  Object.defineProperty(navigator, 'mediaDevices', {
    configurable: true,
    value: { getUserMedia: vi.fn(async () => stream) },
  })
  const server = renderHook(() => useRecorder('uz'))
  await act(async () => server.result.current.start())
  const socket = SocketStub.instances.at(-1)
  if (!socket) throw new Error('socket was not created')
  act(() => socket.onmessage?.({ data: JSON.stringify({ type: 'session.error', error: { message: 'busy' } }) } as MessageEvent<string>))
  expect(server.result.current.status).toBe('error')
  expect(server.result.current.error).toBe('busy')
})
