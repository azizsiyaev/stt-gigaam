import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { beforeEach, expect, test, vi } from 'vitest'
import App from '../App'

const info = { name: 'stt', version: '1', model: { model_id: 'gigaam', backend: 'mock', device: 'cpu', precision: 'fp32' } }

beforeEach(() => {
  vi.stubGlobal('fetch', vi.fn(async () => ({ ok: true, json: async () => info })))
  URL.createObjectURL = vi.fn(() => 'blob:test')
  URL.revokeObjectURL = vi.fn()
})

test('renders the live transcription console', async () => {
  render(<App />)
  expect(screen.getByText('Multilingual speech console')).toBeInTheDocument()
  expect(await screen.findByText('Service online')).toBeInTheDocument()
})

test('switches theme and transcribes a selected file', async () => {
  const fetchMock = vi.fn()
    .mockResolvedValueOnce({ ok: true, json: async () => info })
    .mockResolvedValueOnce({ ok: true, json: async () => ({
      text: 'Assalomu alaykum', language: 'uz', audio_duration_seconds: 2,
      processing_time_ms: 100, real_time_factor: 0.05, model: 'gigaam', backend: 'mock',
    }) })
  vi.stubGlobal('fetch', fetchMock)
  render(<App />)
  fireEvent.click(screen.getByLabelText('Toggle theme'))
  expect(document.documentElement.dataset.theme).toBe('light')
  fireEvent.click(screen.getByText('Audio file'))
  const input = document.querySelector('input[type="file"]')
  if (!input) throw new Error('file input missing')
  fireEvent.change(input, { target: { files: [new File(['wav'], 'sample.wav', { type: 'audio/wav' })] } })
  fireEvent.click(screen.getByText('Transcribe file'))
  expect(await screen.findByText('Assalomu alaykum')).toBeInTheDocument()
  const click = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => undefined)
  fireEvent.click(screen.getByText('JSON'))
  expect(click).toHaveBeenCalled()
  await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(2))
})

test('shows file transcription failures', async () => {
  vi.stubGlobal('fetch', vi.fn()
    .mockResolvedValueOnce({ ok: true, json: async () => info })
    .mockResolvedValueOnce({ ok: false, status: 422, json: async () => ({ error: { message: 'invalid audio' } }) }))
  render(<App />)
  fireEvent.click(screen.getByText('Audio file'))
  const input = document.querySelector('input[type="file"]')
  if (!input) throw new Error('file input missing')
  fireEvent.change(input, { target: { files: [new File(['x'], 'bad.wav')] } })
  fireEvent.click(screen.getByText('Transcribe file'))
  expect(await screen.findByText('invalid audio')).toBeInTheDocument()
})
