import { useEffect, useState, useRef, type ReactNode } from 'react'
import { createRoot } from 'react-dom/client'
import { YoutubeTab } from './youtube'
import {
  Youtube,
  Upload,
  CircleHelp,
  History,
  AudioLines,
  ArrowUpRight,
  Plus,
  Download,
  Video,
  LoaderCircle,
  CircleCheck,
  LockKeyhole,
  Clapperboard,
  Settings as Cog,
  FileVideo2,
  Trash2,
  Sparkles,
  Check,
  X,
  HardDrive,
  ArrowRight,
  TriangleAlert,
  Subtitles,
  PencilLine,
  Play,
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Progress } from '@/components/ui/progress'
import { Help, Modal, Settings } from './settings'
import { FileArt, Google } from './art'
import { Options, LocalBar, QuotaBar, VoiceLibrary, usePreview } from './voice'
import {
  api,
  base,
  fmt,
  count,
  sendFile,
  running,
  time,
  type Studio,
  type Job,
  type Segment,
} from './api'
import '@fontsource-variable/inter/index.css'
import '@fontsource-variable/manrope/index.css'
import './style.css'

const views = [
  [0, 'Estúdio', Clapperboard],
  [3, 'YouTube', Youtube],
  [1, 'Vozes', AudioLines],
  [2, 'Histórico', History],
] as const
function UploadArea({
  file,
  setFile,
  select,
  url,
}: {
  file: File | null
  setFile: (f: File | null) => void
  select: () => void
  url: string
}) {
  const [hover, setHover] = useState(false)
  const [unplayable, setUnplayable] = useState(false)
  useEffect(() => setUnplayable(false), [url])
  return (
    <section className="card upload">
      <h2>
        <Video />
        Vídeo original
      </h2>
      {file ? (
        <div className="loaded">
          {unplayable ? (
            <div className="no-preview">
              <FileVideo2 />
              <span>O navegador não reproduz este formato. Você ainda pode traduzir o vídeo.</span>
            </div>
          ) : (
            <video
              src={url}
              controls
              playsInline
              preload="metadata"
              onError={() => setUnplayable(true)}
            />
          )}
          <div className="filename">
            <FileVideo2 />
            <div>
              <strong title={file.name}>{file.name}</strong>
              <small>{(file.size / 1048576).toFixed(1).replace('.', ',')} MB</small>
            </div>
            <Button
              variant="ghost"
              size="icon"
              aria-label="Remover vídeo"
              onClick={() => setFile(null)}
            >
              <X />
            </Button>
          </div>
        </div>
      ) : (
        <div
          className={'drop ' + (hover ? 'dragging' : '')}
          role="button"
          aria-label="Selecionar vídeo para dublagem"
          tabIndex={0}
          onKeyDown={(e) => {
            if (e.key === 'Enter' || e.key === ' ') {
              e.preventDefault()
              select()
            }
          }}
          onClick={select}
          onDragOver={(e) => {
            e.preventDefault()
            setHover(true)
          }}
          onDragLeave={() => setHover(false)}
          onDrop={(e) => {
            e.preventDefault()
            setHover(false)
            setFile(e.dataTransfer.files[0])
          }}
        >
          <FileArt />
          <h3>{hover ? 'Solte o vídeo aqui' : 'Arraste seu vídeo aqui'}</h3>
          <p>
            MP4, MOV, MKV ou WebM <i>·</i> Até 2 GB
          </p>
          <span className="pick">
            <Upload size={16} />
            Selecionar arquivo
          </span>
        </div>
      )}
      <p className="private">
        <LockKeyhole />O vídeo fica neste computador
      </p>
    </section>
  )
}
function WorkList({
  items,
  open,
  remove,
  newItem,
}: {
  items: Job[]
  open: (j: Job) => void
  remove: (j: Job) => void
  newItem: () => void
}) {
  return (
    <section className="card history">
      {!items.length ? (
        <div className="empty">
          <History />
          <h3>Seu histórico está vazio</h3>
          <p>As dublagens e traduções salvas neste computador aparecerão aqui.</p>
          <Button onClick={newItem}>
            <Plus />
            Nova dublagem
          </Button>
        </div>
      ) : (
        items.map((j) => (
          <div key={j.id} className="work-row">
            <button onClick={() => open(j)}>
              <span className="file-icon">
                <FileVideo2 />
              </span>
              <span className="truncate">
                <b>{j.name}</b>
                <small>
                  {new Date(j.created * 1000).toLocaleDateString('pt-BR')} ·{' '}
                  {j.format.toUpperCase()}
                  {j.duration ? ' · ' + time(j.duration) : ''}
                </small>
              </span>
              <span className={'tag ' + j.status}>
                {j.status === 'done'
                  ? 'Concluída'
                  : j.status === 'review'
                    ? 'Em revisão'
                    : j.status === 'error'
                      ? 'Interrompida'
                      : j.progress + '%'}
              </span>
              <ArrowUpRight size={16} />
            </button>
            {!running(j) && (
              <Button
                variant="ghost"
                size="icon"
                aria-label="Excluir dublagem"
                onClick={() => remove(j)}
              >
                <Trash2 />
              </Button>
            )}
          </div>
        ))
      )}
    </section>
  )
}
function FileLink({ j, kind, children }: { j: Job; kind: string; children: ReactNode }) {
  return (
    <Button variant={kind === 'result' ? 'default' : 'outline'} asChild>
      <a download href={base(j) + '/file/' + kind}>
        {children}
      </a>
    </Button>
  )
}
function Review({
  current,
  parts,
  change,
  save,
}: {
  current: Job
  parts: Segment[]
  change: (p: Segment[]) => void
  save: () => void
}) {
  const video = useRef<HTMLVideoElement>(null)
  return (
    <section className="card review">
      <h2>
        <PencilLine />
        Revisar tradução
        <Button variant="outline" size="sm" onClick={save}>
          <Check />
          Salvar
        </Button>
      </h2>
      <video
        ref={video}
        src={base(current) + '/file/source'}
        controls
        preload="metadata"
        playsInline
      />
      <div className="lines">
        {parts.map((p, i) => (
          <section key={i} className="line">
            <div>
              <button
                className="time"
                onClick={() => {
                  if (video.current) {
                    video.current.currentTime = p.start
                    video.current.play().catch(() => {})
                  }
                }}
              >
                <Play size={11} />
                {time(p.start)}
              </button>
              <span>{p.en}</span>
            </div>
            <textarea
              value={p.pt}
              aria-label={'Fala ' + (i + 1)}
              rows={Math.max(2, Math.ceil(p.pt.length / 65))}
              onChange={(e) =>
                change(parts.map((t, k) => (k === i ? { ...t, pt: e.target.value } : t)))
              }
            />
          </section>
        ))}
      </div>
    </section>
  )
}

function App() {
  const [state, setState] = useState<Studio>()
  const [page, setPage] = useState(location.hash === '#youtube' ? 3 : 0)
  useEffect(() => {
    const update = () => setPage(location.hash === '#youtube' ? 3 : 0)
    window.addEventListener('hashchange', update)
    return () => window.removeEventListener('hashchange', update)
  }, [])
  const [reconnecting, setReconnecting] = useState(false)
  const [modal, setModal] = useState('')
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [voiceId, setVoiceId] = useState('pf_dora')
  const [format, setFormat] = useState('mp4')
  const [file, setFile] = useState<File | null>(null)
  const [url, setUrl] = useState('')
  const [all, setAll] = useState<Job[]>([])
  const [job, setJob] = useState<Job>()
  const [parts, setParts] = useState<Segment[]>([])
  const [deleting, setDeleting] = useState<Job>()
  const [amount, setAmount] = useState(0)
  const [pending, setPending] = useState(false)
  const [upload, setUpload] = useState(-1)
  const picker = useRef<HTMLInputElement>(null)
  const cancel = useRef<AbortController | null>(null)
  const preview = usePreview(setMessage)
  const ping = () => api<Studio>('/api/status').then(setState)
  const history = () => api<Job[]>('/api/jobs').then(setAll)
  const handle = (e: unknown) =>
    setError(
      e instanceof TypeError
        ? 'O estúdio não respondeu. Confira se o servidor está aberto.'
        : (e as Error).message,
    )
  const close = () => setModal('')
  useEffect(() => {
    let active = true
    let retry: number | undefined
    const init = async () => {
      try {
        const [s, list] = await Promise.all([api<Studio>('/api/status'), api<Job[]>('/api/jobs')])
        if (!active) return
        const requested = location.hash.match(/^#trabalho\/([a-f0-9]{32})$/)?.[1]
        const item = requested ? list.find((j) => j.id === requested) : list.find(running)
        const current = item ? await api<Job>(base(item)) : undefined
        if (!active) return
        setAll(list)
        setState(s)
        setError('')
        if (current) show(current)
        else if (requested) setError('A dublagem não está mais no histórico deste computador.')
      } catch (e) {
        if (active) {
          handle(e)
          retry = window.setTimeout(init, 3000)
        }
      }
    }
    init()
    return () => {
      active = false
      window.clearTimeout(retry)
    }
  }, [])
  useEffect(() => {
    if (!state) return
    const target =
      page === 3 ? '#youtube' : page === 0 && job ? '#trabalho/' + job.id : location.pathname
    window.history.replaceState(null, '', target)
  }, [!!state, page, job?.id])
  useEffect(() => {
    if (message) {
      const t = setTimeout(() => setMessage(''), 4800)
      return () => clearTimeout(t)
    }
  }, [message])
  useEffect(() => {
    if (file) {
      const u = URL.createObjectURL(file)
      setUrl(u)
      return () => URL.revokeObjectURL(u)
    }
    setUrl('')
  }, [file])
  function show(j: Job) {
    setJob(j)
    setParts(j.parts || [])
    setVoiceId(j.voice)
    setFormat(j.format)
  }
  useEffect(() => {
    setReconnecting(false)
    if (!job || !running(job)) return
    let active = true
    let timer: number
    const poll = async () => {
      let delay = 1200
      try {
        const j = await api<Job>(base(job))
        if (!active) return
        setError('')
        setReconnecting(false)
        if (!running(j)) {
          show(j)
          Promise.all([ping(), history()]).catch(handle)
          return
        }
        setJob(j)
      } catch (e) {
        if (!active) return
        if (e instanceof TypeError) {
          setReconnecting(true)
          delay = 3500
        } else {
          handle(e)
          return
        }
      }
      if (active) timer = window.setTimeout(poll, delay)
    }
    timer = window.setTimeout(poll, 700)
    return () => {
      active = false
      window.clearTimeout(timer)
    }
  }, [job?.id, job?.status])
  useEffect(() => {
    if (page !== 2) return
    history().catch(handle)
    const t = setInterval(() => history().catch(handle), 3500)
    return () => clearInterval(t)
  }, [page])
  function selectFile(f: File | null) {
    setError('')
    if (f && (!/\.(mp4|webm|mkv|mov)$/i.test(f.name) || f.size > 2 * 1024 ** 3 || !f.size)) {
      setError('Use um vídeo MP4, MOV, MKV ou WebM de até 2 GB.')
      return
    }
    setFile(f)
  }
  function navigate(n: number) {
    preview.play('')
    setPage(n)
    setError('')
  }
  function clear() {
    setJob(undefined)
    setParts([])
    setFile(null)
    navigate(0)
  }
  const choose = (v: string) => {
    setVoiceId(v)
    navigate(0)
  }
  async function run(fn: () => Promise<void>) {
    if (pending) return
    setPending(true)
    setError('')
    try {
      await fn()
    } catch (e) {
      handle(e)
    } finally {
      setPending(false)
    }
  }
  function start() {
    if (!file) {
      picker.current?.click()
      return
    }
    preview.play('')
    run(async () => {
      cancel.current = new AbortController()
      setUpload(0)
      try {
        show(await sendFile(file, voiceId, format, setUpload, cancel.current.signal))
        setFile(null)
      } finally {
        setUpload(-1)
      }
    })
  }
  const reviewing = job?.status === 'review'
  const readLines = () => ({ voice: voiceId, format, lines: parts.map((p) => p.pt) })
  const save = async () => {
    const r = await api<{ count: number }>(base(job!) + '/save', 'POST', readLines())
    setAmount(r.count)
    return r.count
  }
  const accept = () =>
    run(async () => {
      preview.play('')
      await save()
      if (voice?.local) {
        await generate()
        return
      }
      if (!state?.connected) {
        setModal('connect')
        return
      }
      await ping()
      setModal('confirm')
    })
  const generate = async () => {
    close()
    show(await api<Job>(base(job!) + '/generate', 'POST', readLines()))
  }
  const openJob = (j: Job) =>
    run(async () => {
      if (reviewing) await save()
      show(await api<Job>(base(j)))
      setFile(null)
      navigate(0)
    })
  const newJob = () =>
    run(async () => {
      if (reviewing) await save()
      clear()
    })
  const voice = state?.voices.find((v) => v.id === voiceId)
  const q = state && voice && state.quotas[voice.family]
  const wait = upload >= 0 || (job && running(job))
  const title =
    page === 3
      ? 'Baixar do YouTube'
      : page === 1
        ? 'Biblioteca de vozes'
        : page === 2
          ? 'Histórico'
          : reviewing
            ? 'Revise as falas'
            : wait
              ? 'Processando vídeo'
              : job?.status === 'done'
                ? 'Dublagem concluída'
                : job?.status === 'error'
                  ? 'Processamento interrompido'
                  : 'Nova dublagem'
  const desc =
    page === 3
      ? 'Cole um link para baixar o vídeo original ou dublá-lo em português do Brasil.'
      : page === 1
        ? 'Ouça as amostras em português do Brasil e escolha uma voz para a dublagem.'
        : page === 2
          ? 'Acesse as dublagens e os rascunhos salvos neste computador.'
          : reviewing
            ? 'Ajuste o texto em português antes de gerar a voz. Deixe uma fala vazia para silenciá-la.'
            : job
              ? job.name
              : 'Transforme vídeos em inglês em dublagens naturais em português do Brasil.'
  if (!state || !voice)
    return (
      <div className="splash">
        {error ? (
          <>
            {error}
            <Button onClick={() => window.location.reload()}>Tentar novamente</Button>
          </>
        ) : (
          <LoaderCircle className="spin" />
        )}
      </div>
    )
  const need = count(readLines().lines)
  return (
    <>
      <header>
        <div className="wrap top">
          <button aria-label="Dubla · Estúdio" onClick={() => navigate(0)} className="brand">
            <img src="/mark.svg" alt="" />
            Dubla
          </button>
          <nav>
            {views.map(([i, label, Icon]) => (
              <button
                key={label}
                className={page === i ? 'active' : ''}
                onClick={() => navigate(i)}
              >
                <Icon />
                {label}
              </button>
            ))}
          </nav>
          <div className="tools">
            {voice.local ? (
              <button className="local-pill" onClick={() => setModal('help')}>
                <span className="green-dot" />
                Modo local
              </button>
            ) : (
              <Button variant="outline" className="cloud" onClick={() => setModal('connect')}>
                <Google />
                {state.connected ? 'Google conectado' : 'Conectar Google'}
                {state.connected && <span className="green-dot" />}
              </Button>
            )}
            <Button
              variant="ghost"
              size="icon"
              aria-label="Integração opcional com o Google"
              title="Integração opcional com o Google"
              onClick={() => setModal('connect')}
            >
              <Cog />
            </Button>
          </div>
        </div>
      </header>
      <main className="wrap">
        <div className="intro">
          <div>
            <h1>{title}</h1>
            <p>{desc}</p>
          </div>
          {page === 2 || (!page && job) ? (
            <Button variant="outline" onClick={newJob} disabled={pending}>
              <Plus />
              Nova dublagem
            </Button>
          ) : (
            <button className="help" onClick={() => setModal('help')}>
              <CircleHelp />
              Como funciona
            </button>
          )}
        </div>
        {(error || !state.models) && (
          <div role="alert" className="error">
            <TriangleAlert />
            {error || 'Os modelos locais precisam ser instalados. Execute iniciar.sh.'}
            <button aria-label="Dispensar" onClick={() => setError('')}>
              <X />
            </button>
          </div>
        )}
        <input
          hidden
          ref={picker}
          type="file"
          accept=".mov,.mp4,.mkv,.webm"
          onChange={(e) => {
            selectFile(e.target.files?.[0] || null)
            e.target.value = ''
          }}
        />
        <YoutubeTab
          active={page === 3}
          disabled={pending || upload >= 0 || !state.models}
          dub={async (j) => {
            if (reviewing) await save()
            show(j)
            setFile(null)
            navigate(0)
          }}
        />
        {page === 3 ? null : page === 2 ? (
          <WorkList
            items={all}
            open={openJob}
            remove={(j) => {
              setDeleting(j)
              setModal('delete')
            }}
            newItem={newJob}
          />
        ) : page === 1 ? (
          <VoiceLibrary studio={state} voice={voice} choose={choose} preview={preview} />
        ) : wait ? (
          <section className="card working" role="status">
            <span className="pulse">
              <AudioLines />
            </span>
            <h2>{upload >= 0 ? 'Importando vídeo' : job?.stage}</h2>
            <div className="prog">
              <Progress value={upload >= 0 ? upload : job?.progress} />
              <b>{upload >= 0 ? upload : job?.progress}%</b>
            </div>
            {reconnecting ? (
              <p role="alert">
                Reconectando ao estúdio… O vídeo já está salvo. Se o servidor estiver parado,
                execute ./abrir.sh na pasta do Dubla.
              </p>
            ) : (
              <p>
                {job?.status === 'rendering'
                  ? 'Aguarde enquanto o áudio é sincronizado com as imagens.'
                  : 'Você pode acompanhar o progresso pelo histórico.'}
              </p>
            )}
            <Button
              variant="outline"
              disabled={reconnecting}
              onClick={() =>
                upload >= 0
                  ? cancel.current?.abort()
                  : run(async () => {
                      await api(base(job!) + '/cancel', 'POST')
                      setMessage('Cancelamento solicitado.')
                    })
              }
            >
              Cancelar
            </Button>
          </section>
        ) : job?.status === 'error' ? (
          <section className="card working">
            <TriangleAlert size={32} />
            <p>{job.error}</p>
            <Button
              onClick={() => run(async () => show(await api<Job>(base(job) + '/retry', 'POST')))}
            >
              Tentar novamente
            </Button>
          </section>
        ) : job?.status === 'done' ? (
          <section className="card finished">
            {job.format === 'mp4' ? (
              <video controls playsInline src={base(job) + '/file/result?inline=true'} />
            ) : (
              <audio controls src={base(job) + '/file/result?inline=true'} />
            )}
            <div className="result">
              <h2>
                <CircleCheck />
                Tudo pronto
              </h2>
              <p>
                {state.voices.find((v) => v.id === job.voice)?.name} · PT-BR · {time(job.duration)}
              </p>
              <FileLink j={job} kind="result">
                <Download />
                Baixar {job.format.toUpperCase()}
              </FileLink>
              {job.format === 'mp4' && (
                <FileLink j={job} kind="audio">
                  <Download />
                  Baixar MP3
                </FileLink>
              )}
              <FileLink j={job} kind="srt">
                <Subtitles />
                Legendas em SRT
              </FileLink>
            </div>
          </section>
        ) : (
          <div className="studio-grid">
            {job && reviewing ? (
              <Review
                current={job}
                parts={parts}
                change={setParts}
                save={() =>
                  run(async () => {
                    await save()
                    setMessage('Alterações salvas.')
                  })
                }
              />
            ) : (
              <UploadArea
                file={file}
                setFile={selectFile}
                url={url}
                select={() => picker.current?.click()}
              />
            )}
            <div className="panel">
              <Options
                studio={state}
                voice={voice}
                choose={choose}
                format={format}
                change={setFormat}
                preview={preview}
              >
                {reviewing && (
                  <div className="summary">
                    <span>{voice.local ? parts.length + ' falas' : fmt(need) + ' caracteres'}</span>
                    <button
                      className="text-link"
                      onClick={() =>
                        run(async () => {
                          await save()
                          window.location.assign(base(job!) + '/file/srt')
                        })
                      }
                    >
                      <Download size={14} />
                      Baixar SRT
                    </button>
                  </div>
                )}
                <Button
                  className="primary"
                  onClick={reviewing ? accept : start}
                  disabled={pending || !state.models || (reviewing && !need)}
                >
                  {pending ? <LoaderCircle className="spin" /> : <Sparkles />}
                  {reviewing ? 'Gerar dublagem' : 'Iniciar dublagem'}
                </Button>
              </Options>
              {reviewing && voice.local && (
                <p className="private">
                  <HardDrive />
                  Voz gerada localmente, sem custo de API
                </p>
              )}
              {reviewing && job.error && <p className="error">{job.error}</p>}
            </div>
          </div>
        )}
        {page === 0 && voice.local && <LocalBar open={() => setModal('help')} />}
        {page === 0 && q && (
          <QuotaBar
            q={q}
            open={() => {
              ping().catch(handle)
              setModal('quota')
            }}
          />
        )}
      </main>
      {(modal === 'connect' || modal === 'quota') && (
        <Settings
          state={state}
          refresh={(s) => {
            setState(s)
            if (!s.connected && !voice.local) setVoiceId('pf_dora')
          }}
          close={close}
          quota={modal === 'quota'}
        />
      )}
      {modal === 'help' &&
        (page === 3 ? (
          <Modal
            title="Baixar do YouTube"
            description="Use um link para um vídeo público que você esteja autorizado a baixar."
            close={close}
          >
            <p className="note">
              Escolha a qualidade máxima e clique em Baixar vídeo. O Dubla tenta salvar o MP4 pelo
              navegador. Se o navegador bloquear, clique em Salvar MP4. A resolução pode ser menor
              que a selecionada.
            </p>
            <p className="note">
              Para assistir, clique no título. Dublar inicia a transcrição em inglês. Você poderá
              ajustar as falas e a voz antes de gerar a versão em português. O arquivo original fica
              disponível na aba YouTube.
            </p>
            <p className="note">
              Listas, transmissões em andamento e vídeos que exigem login não são aceitos.
            </p>
            <Button onClick={close}>Entendi</Button>
          </Modal>
        ) : (
          <Help close={close} />
        ))}
      {modal === 'confirm' && q && (
        <Modal
          title="Gerar dublagem"
          description={
            voice.name + ' · ' + voice.family + ' · Português (BR) · ' + format.toUpperCase()
          }
          close={close}
        >
          <div className="bill">
            <span>
              Texto a enviar ao Google <b>{fmt(amount)} caracteres</b>
            </span>
            <span>
              Saldo local disponível <b>{fmt(q.remaining)} caracteres</b>
            </span>
          </div>
          {amount > q.remaining ? (
            <p className="error">
              O texto excede o saldo local deste mês. Edite as falas ou escolha outra família de
              voz.
            </p>
          ) : (
            <p className="note">
              A narração substitui a faixa de áudio inteira, inclusive música e outros sons. O
              limite local considera apenas o uso registrado aqui. Confira outros projetos antes de
              confirmar.
            </p>
          )}
          <Button variant="outline" onClick={() => setModal('quota')}>
            Conferir franquia mensal
          </Button>
          <Button disabled={amount > q.remaining || pending} onClick={() => run(generate)}>
            Confirmar e gerar <ArrowRight />
          </Button>
        </Modal>
      )}
      {modal === 'delete' && deleting && (
        <Modal
          title="Excluir dublagem?"
          description={
            'Os arquivos locais de “' +
            deleting.name +
            '” serão apagados. O consumo do Google continuará registrado.'
          }
          close={close}
        >
          <Button variant="outline" onClick={close}>
            Cancelar
          </Button>
          <Button
            variant="destructive"
            onClick={() =>
              run(async () => {
                close()
                await api(base(deleting), 'DELETE')
                if (deleting.id === job?.id) {
                  setJob(undefined)
                  setParts([])
                }
                await history()
              })
            }
          >
            Excluir arquivos
          </Button>
        </Modal>
      )}
      {message && (
        <button className="toast" role="status" onClick={() => setMessage('')}>
          {message}
          <X size={15} />
        </button>
      )}
    </>
  )
}
createRoot(document.getElementById('root')!).render(<App />)
