import { afterEach, expect, test, vi } from 'vitest'
import { fetchInfo, transcribeFile, websocketUrl } from '../services/api'

afterEach(() => vi.unstubAllGlobals())

test('fetches service information', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => ({ ok: true, json: async () => ({ name: 'stt' }) })))
  await expect(fetchInfo()).resolves.toMatchObject({ name: 'stt' })
})

test('reports service information failure', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => ({ ok: false })))
  await expect(fetchInfo()).rejects.toThrow('unavailable')
})

test('uploads a file and returns transcription', async () => {
  vi.stubGlobal('fetch', vi.fn(async (_url: string, options: RequestInit) => {
    expect(options.method).toBe('POST')
    expect(options.body).toBeInstanceOf(FormData)
    return { ok: true, json: async () => ({ text: 'hello' }) }
  }))
  await expect(transcribeFile(new File(['audio'], 'a.wav'), 'uz')).resolves.toMatchObject({ text: 'hello' })
})

test('uses structured and fallback upload errors', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => ({ ok: false, status: 422, json: async () => ({ error: { message: 'bad audio' } }) })))
  await expect(transcribeFile(new File(['x'], 'a.wav'), 'auto')).rejects.toThrow('bad audio')
  vi.stubGlobal('fetch', vi.fn(async () => ({ ok: false, status: 500, json: async () => { throw new Error('no json') } })))
  await expect(transcribeFile(new File(['x'], 'a.wav'), 'auto')).rejects.toThrow('(500)')
})

test('builds websocket URLs for page protocol', () => {
  Object.defineProperty(window, 'location', { configurable: true, value: { protocol: 'https:', host: 'stt.test' } })
  expect(websocketUrl()).toBe('wss://stt.test/v1/audio/stream')
})
