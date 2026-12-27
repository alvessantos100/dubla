import { useState, type ReactNode } from 'react'
import {
  ExternalLink,
  ShieldCheck,
  LoaderCircle,
  Check,
  ArrowRight,
  KeyRound,
  AudioLines,
  Video,
  Languages,
  Info,
  WalletCards,
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Google } from './art'
import { api, fmt, type Studio, type Quota } from './api'

export function Modal({
  title,
  description,
  children,
  close,
}: {
  title: ReactNode
  description: string
  children: ReactNode
  close: () => void
}) {
  return (
    <Dialog
      open
      onOpenChange={(v) => {
        if (!v) close()
      }}
    >
      <DialogContent className="modal" onOpenAutoFocus={(e) => e.preventDefault()}>
        <DialogHeader>
          <DialogTitle className="modal-title">{title}</DialogTitle>
          <DialogDescription>{description}</DialogDescription>
        </DialogHeader>
        {children}
      </DialogContent>
    </Dialog>
  )
}
const link = (url: string, label: string) => (
  <a href={url} target="_blank" rel="noreferrer" className="text-link">
    {label}
    <ExternalLink size={13} />
  </a>
)
export function Help({ close }: { close: () => void }) {
  return (
    <Modal
      title="Como funciona"
      description="As vozes do Kokoro funcionam sem internet e sem conta do Google."
      close={close}
    >
      <div className="steps">
        <div>
          <Video />
          <p>
            <strong>Selecione o vídeo</strong>Use um arquivo em inglês de até 2 GB e 2 horas.
            Escolha a voz e a saída em MP4 ou MP3.
          </p>
        </div>
        <div>
          <Languages />
          <p>
            <strong>Revise a tradução</strong>O Whisper transcreve o inglês e o OPUS-MT traduz neste
            computador. Corrija nomes e expressões e baixe as legendas, se quiser.
          </p>
        </div>
        <div>
          <AudioLines />
          <p>
            <strong>Gere a dublagem</strong>Dora, Alex e Santa rodam neste computador. As vozes
            opcionais do Google só enviam o texto traduzido após sua confirmação.
          </p>
        </div>
      </div>
      <div className="hint">
        <Info />
        <span>
          Uma voz substitui toda a faixa original, incluindo sons de fundo. O app ajusta a duração
          das falas. Se alguma ficar acelerada, encurte o texto antes de gerar.
        </span>
      </div>
      <Button onClick={close}>Entendi</Button>
    </Modal>
  )
}
function Usage({ q, refresh }: { q: Quota; refresh: (s: Studio) => void }) {
  const [n, setN] = useState(String(q.external))
  const [error, setError] = useState('')
  return (
    <div className="use-line">
      <strong>{q.family}</strong>
      <span>
        {fmt(q.used)} usados aqui · {fmt(q.remaining)} disponíveis
      </span>
      <Label htmlFor={q.family} className="text-xs">
        Caracteres usados fora do Dubla neste mês
      </Label>
      <div className="inline-save">
        <Input
          id={q.family}
          type="number"
          min="0"
          value={n}
          onChange={(e) => setN(e.target.value)}
        />
        <Button
          variant="outline"
          disabled={!n || +n === q.external || +n < 0 || !Number.isInteger(+n)}
          onClick={async () => {
            try {
              refresh(
                await api<Studio>('/api/quota', 'POST', { family: q.family, external: Number(n) }),
              )
              setError('')
            } catch (e) {
              setError((e as Error).message)
            }
          }}
        >
          Salvar
        </Button>
      </div>
      {error && <span role="alert">{error}</span>}
    </div>
  )
}
export function Settings({
  state,
  refresh,
  close,
  quota,
}: {
  state: Studio
  refresh: (s: Studio) => void
  close: () => void
  quota: boolean
}) {
  const [usage, setUsage] = useState(quota)
  const [key, setKey] = useState('')
  const [loading, setLoading] = useState(false)
  const [err, setErr] = useState('')
  async function submit(remove = false) {
    setLoading(true)
    setErr('')
    try {
      refresh(
        await api<Studio>(
          '/api/google',
          remove ? 'DELETE' : 'POST',
          remove ? undefined : { key: key.trim() },
        ),
      )
      setKey('')
    } catch (e) {
      setErr((e as Error).message)
    } finally {
      setLoading(false)
    }
  }
  return (
    <Modal
      title={
        <>
          <Google />
          Google Cloud
        </>
      }
      description="Integração opcional. Para usar as vozes locais, basta fechar esta janela."
      close={close}
    >
      <div className="toggle">
        <button className={!usage ? 'picked' : ''} onClick={() => setUsage(false)}>
          <KeyRound />
          Conexão
        </button>
        <button className={usage ? 'picked' : ''} onClick={() => setUsage(true)}>
          <WalletCards />
          Franquia
        </button>
      </div>
      {usage ? (
        <div className="settings">
          <div className="hint">
            <ShieldCheck />
            <span>
              O Dubla usa até 90% da franquia de cada família por mês. Informe o uso de outros
              projetos da mesma conta de faturamento. O Google pode cobrar excedentes externos.
            </span>
          </div>
          {Object.values(state.quotas).map((q) => (
            <Usage q={q} key={q.family} refresh={refresh} />
          ))}
          <p>
            Contagem em caracteres, renovada no início do mês pelo horário do Pacífico. Tentativas
            com falha também entram no limite local.{' '}
            {link('https://cloud.google.com/text-to-speech/pricing', 'Preços do Google')}
          </p>
        </div>
      ) : (
        <div className="settings">
          {state.connected ? (
            <>
              <div className="hint success">
                <Check />
                <span>
                  Google Cloud conectado{' '}
                  {state.env ? 'por variável de ambiente' : 'neste computador'}.
                </span>
              </div>
              <p>
                O app envia somente os trechos traduzidos para a Cloud Text-to-Speech API. As
                prévias usam amostras públicas do Google.
              </p>
              {!state.env && (
                <Button variant="outline" disabled={loading} onClick={() => submit(true)}>
                  Desconectar deste computador
                </Button>
              )}
              <Button onClick={close}>Voltar ao estúdio</Button>
            </>
          ) : (
            <>
              <ol>
                <li>
                  Selecione um projeto com faturamento ativo no{' '}
                  {link('https://console.cloud.google.com/billing/linkedaccount', 'Google Cloud')}.
                </li>
                <li>
                  Ative a{' '}
                  {link(
                    'https://console.cloud.google.com/apis/library/texttospeech.googleapis.com',
                    'Cloud Text-to-Speech API',
                  )}{' '}
                  nesse projeto.
                </li>
                <li>
                  Em {link('https://console.cloud.google.com/apis/credentials', 'Credenciais')},
                  crie uma chave de API e restrinja o uso à Cloud Text-to-Speech API.
                </li>
              </ol>
              <form
                className="settings"
                onSubmit={(e) => {
                  e.preventDefault()
                  submit()
                }}
              >
                <Label htmlFor="key">Chave de API do Google</Label>
                <Input
                  autoComplete="off"
                  id="key"
                  placeholder="Cole a chave aqui"
                  value={key}
                  type="password"
                  onChange={(e) => setKey(e.target.value)}
                />
                <p>
                  A chave fica no seu perfil local. A verificação consulta as vozes disponíveis e
                  não gera áudio.
                </p>
                <div className="hint">
                  <ShieldCheck />
                  <span>
                    Se já usou vozes do Google neste mês, registre os caracteres em{' '}
                    <button className="text-link" type="button" onClick={() => setUsage(true)}>
                      Franquia
                    </button>
                    . O controle local não vê outros apps.
                  </span>
                </div>
                <Button disabled={loading || key.trim().length < 10}>
                  {loading ? <LoaderCircle className="spin" /> : <Google />} Verificar e conectar{' '}
                  <ArrowRight />
                </Button>
              </form>
            </>
          )}
          {err && (
            <p className="error" role="alert">
              {err}
            </p>
          )}
        </div>
      )}
    </Modal>
  )
}
