import { useEffect, useRef, useState } from 'react'
import {
  Youtube,
  Link2,
  Download,
  ArrowRight,
  FileVideo2,
  Clapperboard,
  Clock3,
  Trash2,
  RotateCcw,
  LoaderCircle,
  X,
  Info,
  TriangleAlert,
  CheckCircle2,
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Progress } from '@/components/ui/progress'
import { api, time, type Job } from './api'
import { Modal } from './settings'

type Item = {
  id: string
  key: string
  title: string
  quality: number
  height?: number
  duration: number
  channel: string
  state: 'queued' | 'running' | 'ready' | 'failed' | 'cancelled'
  percent: number
  message: string
  size: number
}
const path = (id: string) => '/api/youtube/' + id
const busy = (it: Item) => it.state === 'queued' || it.state === 'running'
const mb = (n: number) =>
  (n / 1048576).toLocaleString('pt-BR', { maximumFractionDigits: 1 }) + ' MB'
const qualities = ['1080', '720', '480', '360']

export function YoutubeTab({
  active,
  dub,
  disabled,
}: {
  active: boolean
  dub: (j: Job) => void | Promise<void>
  disabled: boolean
}) {
  const [url, setUrl] = useState('')
  const [quality, setQuality] = useState('720')
  const [items, setItems] = useState<Item[]>([])
  const [pending, setPending] = useState(false)
  const [error, setError] = useState('')
  const [remove, setRemove] = useState<Item>()
  const [preview, setPreview] = useState<Item>()
  const auto = useRef(new Set<string>())
  const request = useRef(0)
  const running = items.some(busy)
  const refresh = async () => {
    const seq = ++request.current
    const list = await api<Item[]>('/api/youtube')
    if (seq !== request.current) return
    setItems(list)
    for (const it of list) {
      if (busy(it) || !auto.current.delete(it.id) || it.state !== 'ready') continue
      const link = document.createElement('a')
      link.href = path(it.id) + '/mp4'
      link.download = it.title + '.mp4'
      document.body.appendChild(link)
      link.click()
      link.remove()
    }
  }
  useEffect(() => {
    if (!active && !running) return
    const reload = () =>
      refresh().catch(() =>
        setError('O estúdio não respondeu. Verifique se o servidor está aberto.'),
      )
    reload()
    const timer = setInterval(reload, running ? 1100 : 9000)
    return () => {
      clearInterval(timer)
      request.current++
    }
  }, [running, active])
  async function action(fn: () => Promise<void>) {
    if (pending) return
    setPending(true)
    setError('')
    try {
      await fn()
      await refresh()
    } catch (e) {
      setError(
        e instanceof TypeError ? 'Não foi possível acessar o estúdio.' : (e as Error).message,
      )
    } finally {
      setPending(false)
    }
  }
  function start(address: string, resolution: string) {
    action(async () => {
      const item = await api<Item>('/api/youtube', 'POST', {
        url: address.trim(),
        quality: Number(resolution),
      })
      auto.current.add(item.id)
      setUrl('')
    })
  }
  return (
    <div hidden={!active}>
      <section className="card yt-box">
        <h2>
          <span className="yt-icon">
            <Youtube />
          </span>
          Link do vídeo
        </h2>
        <form
          onSubmit={(e) => {
            e.preventDefault()
            start(url, quality)
          }}
        >
          <div className="yt-url">
            <Label htmlFor="youtube-url" className="sr-only">
              Link do YouTube
            </Label>
            <Link2 size={18} />
            <Input
              id="youtube-url"
              autoComplete="off"
              type="text"
              inputMode="url"
              maxLength={2048}
              placeholder="Cole o link do YouTube aqui"
              value={url}
              onChange={(e) => {
                setUrl(e.target.value)
                setError('')
              }}
            />
            {url && (
              <button
                type="button"
                aria-label="Limpar link"
                onClick={() => {
                  setUrl('')
                  setError('')
                }}
              >
                <X size={16} />
              </button>
            )}
          </div>
          <Select value={quality} onValueChange={setQuality}>
            <SelectTrigger aria-label="Qualidade máxima" className="yt-quality">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {qualities.map((q) => (
                <SelectItem key={q} value={q}>
                  Até {q}p
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          <Button type="submit" className="primary" disabled={pending || !url.trim()}>
            {pending ? <LoaderCircle className="spin" /> : <Download />}Baixar vídeo
          </Button>
        </form>
        <p className="yt-caption">
          MP4 com áudio <i>·</i> Até 2 GB e 2 horas <i>·</i> Aceita vídeos e Shorts
        </p>
        {error && (
          <div className="error" role="alert">
            <TriangleAlert />
            {error}
            <button aria-label="Dispensar erro" onClick={() => setError('')}>
              <X />
            </button>
          </div>
        )}
      </section>
      <section className="card yt-list">
        <h2>
          <Clock3 />
          Downloads <span>{items.length}</span>
        </h2>
        {!items.length ? (
          <div className="yt-empty">
            <span className="file-icon">
              <FileVideo2 />
            </span>
            <h3>Nenhum download ainda</h3>
            <p>
              Quando o vídeo estiver pronto, você poderá salvá-lo em MP4 ou enviá-lo ao estúdio.
            </p>
          </div>
        ) : (
          items.map((it) => {
            const ready = it.state === 'ready'
            return (
              <article key={it.id} className="yt-row">
                <span className="file-icon">
                  {ready ? (
                    <CheckCircle2 />
                  ) : busy(it) ? (
                    <LoaderCircle className="spin" />
                  ) : (
                    <FileVideo2 />
                  )}
                </span>
                <div className="yt-details">
                  {ready ? (
                    <button
                      className="yt-title"
                      onClick={() => setPreview(it)}
                      title="Assistir ao vídeo"
                    >
                      {it.title}
                    </button>
                  ) : (
                    <b>{it.title}</b>
                  )}
                  {ready ? (
                    <p>
                      {[
                        it.channel,
                        time(it.duration),
                        it.height ? it.height + 'p' : 'MP4',
                        mb(it.size),
                      ]
                        .filter(Boolean)
                        .join(' · ')}
                    </p>
                  ) : busy(it) ? (
                    <>
                      <p>
                        {it.message} · {it.percent}% {it.size > 0 && ' · ' + mb(it.size)}
                      </p>
                      <Progress value={it.percent} />
                    </>
                  ) : (
                    <p role={it.state === 'failed' ? 'alert' : undefined}>{it.message}</p>
                  )}
                </div>
                <div className="yt-acts">
                  {ready ? (
                    <>
                      <Button variant="outline" asChild>
                        <a download href={path(it.id) + '/mp4'}>
                          <Download />
                          Salvar MP4
                        </a>
                      </Button>
                      <Button
                        disabled={pending || disabled}
                        onClick={() =>
                          action(async () => {
                            await dub(await api<Job>(path(it.id) + '/dub', 'POST'))
                          })
                        }
                      >
                        <Clapperboard />
                        Dublar
                        <ArrowRight />
                      </Button>
                    </>
                  ) : busy(it) ? (
                    <Button
                      variant="outline"
                      disabled={pending}
                      onClick={() =>
                        action(async () => {
                          auto.current.delete(it.id)
                          await api(path(it.id) + '/cancel', 'POST')
                        })
                      }
                    >
                      Cancelar
                    </Button>
                  ) : (
                    <Button
                      variant="outline"
                      disabled={pending}
                      onClick={() => start('https://youtu.be/' + it.key, String(it.quality))}
                    >
                      <RotateCcw />
                      Tentar de novo
                    </Button>
                  )}
                  {!busy(it) && (
                    <Button
                      variant="ghost"
                      size="icon"
                      aria-label="Remover download"
                      onClick={() => setRemove(it)}
                    >
                      <Trash2 />
                    </Button>
                  )}
                </div>
              </article>
            )
          })
        )}
      </section>
      <div className="yt-notice">
        <Info size={15} />
        Baixe apenas vídeos seus ou que você tem autorização para baixar. O download usa a internet
        e dispensa login.
      </div>
      {preview && (
        <Modal
          title="Vídeo original"
          description={preview.title}
          close={() => setPreview(undefined)}
        >
          <video
            className="yt-watch"
            controls
            playsInline
            src={path(preview.id) + '/mp4?inline=true'}
          />
          <Button asChild>
            <a download href={path(preview.id) + '/mp4'}>
              <Download />
              Salvar MP4
            </a>
          </Button>
        </Modal>
      )}
      {remove && (
        <Modal
          title="Remover download?"
          description={
            'O Dubla vai excluir a cópia de “' +
            remove.title +
            '” da lista de downloads. As dublagens e os arquivos salvos no computador serão mantidos.'
          }
          close={() => setRemove(undefined)}
        >
          <Button variant="outline" onClick={() => setRemove(undefined)}>
            Cancelar
          </Button>
          <Button
            variant="destructive"
            onClick={() =>
              action(async () => {
                setRemove(undefined)
                await api(path(remove.id), 'DELETE')
              })
            }
          >
            Remover
          </Button>
        </Modal>
      )}
    </div>
  )
}
