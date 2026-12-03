export type Language = 'auto' | 'ru' | 'uz'

export interface ServiceInfo {
  name: string
  version: string
  model: { model_id: string; backend: string; device: string; precision: string }
}

export interface Transcription {
  text: string
  raw_text?: string
  language?: string
  audio_duration_seconds: number
  processing_time_ms: number
  real_time_factor: number
  model: string
  backend: string
}

export const apiBase = import.meta.env.VITE_API_BASE ?? ''

export async function fetchInfo(): Promise<ServiceInfo> {
  const response = await fetch(`${apiBase}/v1/info`)
  if (!response.ok) throw new Error('Service information is unavailable')
  return response.json() as Promise<ServiceInfo>
}

export async function transcribeFile(file: File, language: Language): Promise<Transcription> {
  const data = new FormData()
  data.append('file', file)
  data.append('language', language)
  data.append('response_format', 'verbose_json')
  const response = await fetch(`${apiBase}/v1/audio/transcriptions`, { method: 'POST', body: data })
  if (!response.ok) {
    const body = await response.json().catch(() => null) as { error?: { message?: string } } | null
    throw new Error(body?.error?.message ?? `Transcription failed (${response.status})`)
  }
  return response.json() as Promise<Transcription>
}

export function websocketUrl(): string {
  if (import.meta.env.VITE_WS_URL) return import.meta.env.VITE_WS_URL
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
  return `${protocol}//${window.location.host}/v1/audio/stream`
}
