import { useRef, useEffect, useState } from 'react'
import {
  Play,
  Square,
  AudioLines,
  Video,
  SlidersHorizontal,
  ArrowRight,
  ChevronRight,
  ShieldCheck,
  Check,
  FileAudio2,
  Clapperboard,
  HardDrive,
  Infinity as Unlimited,
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Label } from '@/components/ui/label'
import {
  Select,
  SelectContent,
  SelectTrigger,
  SelectItem,
  SelectGroup,
  SelectLabel,
} from '@/components/ui/select'
import { Flag } from './art'
import { fmt, type Studio, type Quota, type Voice } from './api'

export function Badge({ voice }: { voice: Voice }) {
  const tones = ['violet', 'teal', 'rose', 'ocean', 'sunset', 'blue']
  const tone = tones[Array.from(voice.id).reduce((s, c) => s + c.charCodeAt(0), 0) % tones.length]
  return (
    <span className="voice-item">
      <span
        className={'orb ' + (voice.name === 'Dora' || voice.name === 'Aoede' ? 'violet' : tone)}
      >
        <AudioLines />
      </span>
      <span>
        <b>{voice.name}</b>
        <small>
          {voice.gender} <i>·</i> {voice.family}
        </small>
      </span>
    </span>
  )
}
export function usePreview(notify: (s: string) => void) {
  const active = useRef<HTMLAudioElement | null>(null)
  const [playing, setPlaying] = useState('')
  useEffect(
    () => () => {
      active.current?.pause()
    },
    [],
  )
  const play = (id: string) => {
    active.current?.pause()
    active.current = null
    setPlaying('')
    if (!id || playing === id) return
    const a = new Audio(
      id.startsWith('p') && !id.startsWith('pt-BR-')
        ? '/api/preview/' + id
        : 'https://docs.cloud.google.com/static/text-to-speech/docs/audio/' + id + '.wav',
    )
    active.current = a
    setPlaying(id)
    a.onended = () => {
      if (active.current === a) setPlaying('')
    }
    void a.play().catch(() => {
      if (active.current === a) {
        setPlaying('')
        notify(
          id.startsWith('pt-BR-')
            ? 'Prévia indisponível. Confira a conexão com o catálogo do Google.'
            : 'Não foi possível reproduzir a prévia local.',
        )
      }
    })
  }
  return { play, playing }
}
export type AudioPreview = ReturnType<typeof usePreview>
export function Listen({ preview, id }: { preview: AudioPreview; id: string }) {
  const on = preview.playing === id
  const label = on ? 'Parar prévia' : 'Ouvir prévia'
  return (
    <Button
      variant="outline"
      title={label}
      aria-label={label}
      className={'listen ' + (on ? 'is-playing' : '')}
      onClick={() => preview.play(id)}
    >
      {on ? <Square fill="currentColor" /> : <Play fill="currentColor" />}
    </Button>
  )
}
const families = (studio: Studio) => [
  'Kokoro',
  ...(studio.connected ? Object.keys(studio.quotas) : []),
]
export function LocalBar({ open }: { open: () => void }) {
  return (
    <button className="quota-card local-card" onClick={open}>
      <span className="limit-icon">
        <HardDrive />
      </span>
      <span className="quota-left">
        <strong>Processamento local</strong>
        <span>O vídeo, a tradução e a voz ficam no seu computador.</span>
      </span>
      <span className="unlimited">
        <Unlimited size={18} />
        Sem limite de minutos
      </span>
      <ChevronRight size={18} />
    </button>
  )
}
export function QuotaBar({ q, open }: { q: Quota; open: () => void }) {
  const value = Math.min(100, (100 * (q.used + q.external)) / q.cap)
  return (
    <button className="quota-card" onClick={open}>
      <span className="limit-icon">
        <ShieldCheck />
      </span>
      <span className="quota-left">
        <strong>Franquia mensal</strong>
        <span>Google Cloud · {q.family}</span>
      </span>
      <span className="meter">
        <span>
          <span>
            <strong>{fmt(q.used + q.external)}</strong> de {fmt(q.cap)} caracteres
          </span>
          <b>{value.toLocaleString('pt-BR', { maximumFractionDigits: 1 })}%</b>
        </span>
        <span className="bar">
          <span style={{ width: value + '%' }} />
        </span>
      </span>
      <ChevronRight size={18} />
    </button>
  )
}

type Props = {
  studio: Studio
  voice: Voice
  choose: (id: string) => void
  format: string
  change: (s: string) => void
  preview: AudioPreview
  children: React.ReactNode
}
export function Options({ studio, voice, choose, format, change, preview, children }: Props) {
  return (
    <section className="card options">
      <h2>
        <SlidersHorizontal />
        Configurações
      </h2>
      <div className="options-fields">
        <div className="field">
          <span className="field-label">Idiomas</span>
          <div className="langs">
            <span>
              <Flag />
              Inglês
            </span>
            <ArrowRight size={16} />
            <span>
              <Flag br />
              Português (BR)
            </span>
          </div>
        </div>
        <div className="field">
          <Label htmlFor="voice" className="field-label">
            Voz da dublagem
          </Label>
          <div className="voice-picker">
            <Select
              value={voice.id}
              onValueChange={(id) => {
                preview.play('')
                choose(id)
              }}
            >
              <SelectTrigger id="voice" className="voice-trigger">
                <Badge voice={voice} />
              </SelectTrigger>
              <SelectContent position="popper" sideOffset={5} className="voice-list">
                {families(studio).map((family) => (
                  <SelectGroup key={family}>
                    <SelectLabel>
                      {family === 'Kokoro' ? 'Vozes locais · Kokoro' : family}
                    </SelectLabel>
                    {studio.voices
                      .filter((v) => v.family === family)
                      .map((v) => (
                        <SelectItem textValue={v.name} key={v.id} value={v.id}>
                          <Badge voice={v} />
                        </SelectItem>
                      ))}
                  </SelectGroup>
                ))}
              </SelectContent>
            </Select>
            <Listen preview={preview} id={voice.id} />
          </div>
        </div>
        <div className="field">
          <span className="field-label">Formato de saída</span>
          <div className="toggle" role="group" aria-label="Formato de saída">
            {[
              ['mp4', 'Vídeo'],
              ['mp3', 'Áudio'],
            ].map(([ext, title]) => (
              <button
                key={ext}
                aria-pressed={format === ext}
                className={format === ext ? 'picked' : ''}
                onClick={() => change(ext)}
              >
                {ext === 'mp4' ? <Video /> : <FileAudio2 />}
                {title} <span>{ext.toUpperCase()}</span>
              </button>
            ))}
          </div>
        </div>
      </div>
      {children}
    </section>
  )
}
export function VoiceLibrary({
  studio,
  voice,
  choose,
  preview,
}: {
  studio: Studio
  voice: Voice
  choose: (v: string) => void
  preview: AudioPreview
}) {
  return (
    <div className="library">
      {families(studio).map((f) => (
        <section key={f}>
          <h2>
            <AudioLines />
            {f === 'Kokoro' ? 'Vozes locais · Kokoro' : f}
          </h2>
          <div className="voice-grid">
            {studio.voices
              .filter((v) => v.family === f)
              .map((v) => (
                <div
                  key={v.id}
                  className={'card voice-row ' + (voice.id === v.id ? 'current' : '')}
                >
                  <button
                    className="voice-choice"
                    onClick={() => choose(v.id)}
                    title="Usar no estúdio"
                  >
                    <Badge voice={v} />
                    {voice.id === v.id ? <Check /> : <Clapperboard />}
                  </button>
                  <Listen preview={preview} id={v.id} />
                </div>
              ))}
          </div>
        </section>
      ))}
    </div>
  )
}
