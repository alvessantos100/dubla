export type Voice = { local: boolean; id: string; family: string; name: string; gender: string }
export type Quota = {
  family: string
  used: number
  external: number
  remaining: number
  cap: number
  total: number
  month: string
}
export type Studio = {
  env: boolean
  connected: boolean
  models: boolean
  quotas: Record<string, Quota>
  voices: Voice[]
}
export type Segment = { start: number; end: number; en: string; pt: string }
export type Job = {
  id: string
  name: string
  status: string
  stage: string
  error: string
  size: number
  voice: string
  format: string
  progress: number
  parts?: Segment[]
  created: number
  duration: number
}
export const base = (j: Job) => '/api/jobs/' + j.id
export const fmt = (n: number) => n.toLocaleString('pt-BR')
export const time = (n: number) => {
  const secs = Math.floor(n)
  return [Math.floor(secs / 3600), Math.floor(secs / 60) % 60, secs % 60]
    .slice(secs >= 3600 ? 0 : 1)
    .map((a) => String(a).padStart(2, '0'))
    .join(':')
}
export const count = (lines: string[]) =>
  Array.from(new Set(lines.map((t) => t.trim()))).reduce((a, t) => a + Array.from(t).length, 0)
export const running = (j: Job) => ['queued', 'rendering', 'preparing'].includes(j.status)
export async function api<T>(path: string, method = 'GET', data?: unknown): Promise<T> {
  const res = await fetch(path, {
    method,
    headers: { 'X-Dubla': 'studio', 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
  if (!res.ok)
    throw new Error(
      (await res.json().catch(() => null))?.detail || 'Não foi possível concluir a solicitação.',
    )
  return res.json()
}
export function sendFile(
  file: File,
  voice: string,
  output: string,
  progress: (p: number) => void,
  signal: AbortSignal,
) {
  return new Promise<Job>((resolve, reject) => {
    const data = new URLSearchParams({ name: file.name, voice_id: voice, output })
    const req = new XMLHttpRequest()
    req.open('POST', '/api/jobs?' + data)
    req.setRequestHeader('X-Dubla', 'studio')
    req.responseType = 'json'
    req.upload.onprogress = (e) => progress(Math.round((100 * e.loaded) / e.total))
    req.onload = () =>
      req.status === 200
        ? resolve(req.response)
        : reject(new Error(req.response?.detail || 'Falha ao enviar o vídeo.'))
    req.onerror = () => reject(new Error('O estúdio local não respondeu.'))
    req.onabort = () => reject(new Error('Envio cancelado.'))
    signal.addEventListener('abort', () => req.abort())
    req.send(file)
  })
}
