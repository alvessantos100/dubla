# Contribuir com o Dubla

Comece pelas [instruções de instalação](README.md#instalação). Ao descrever um problema, informe o sistema, a versão do Python e a etapa em que ocorreu. Use dados sintéticos e oculte vídeos, nomes, chaves e caminhos pessoais.

## Ambiente de desenvolvimento

Para preparar o projeto completo sem abrir o servidor, execute `./iniciar.sh --setup`. Para trabalhar só na interface ou na API, é possível instalar as dependências sem baixar modelos.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt ruff==0.14.10
npm ci --prefix tools
npm ci --prefix web
npm run build --prefix web
```

Inicie a API com `python -m uvicorn server.app:app --host 127.0.0.1 --port 8731`. Em outro terminal, use `npm run dev --prefix web`. O Vite encaminha as chamadas de `/api` ao servidor local. Sem os modelos, o estúdio avisa que a dublagem está indisponível.

Mantenha um único processo de servidor por pasta de dados. O servidor guarda a fila em memória e recupera os trabalhos a partir dos arquivos em disco. Para separar os dados de desenvolvimento, defina `DUBLA_DATA` com um caminho absoluto antes de executar o instalador e o servidor.

## Verificações

Com o ambiente virtual ativado e o FFmpeg instalado, rode os comandos na raiz.

```bash
ruff check .
ruff format --check .
python -m unittest discover -s tests -v
npm run build --prefix web
(cd web && npx playwright install --with-deps chromium --only-shell)
npm run test:e2e --prefix web
```

O Playwright inicia uma instância separada na porta 18731. Os testes de navegação simulam somente o sinal de disponibilidade dos modelos. Os testes da API simulam os serviços externos e verificam limites, cache, retomada e transferência de um download para o estúdio.

### Dublagem completa

Após preparar os modelos, use um MP4 curto em inglês com várias frases e a palavra “video”. O teste verifica a tradução, o SRT, os codecs e a duração das duas exportações, com as chamadas ao Google bloqueadas.

```bash
DUBLA_TEST_VIDEO=/caminho/para/amostra.mp4 python -m unittest discover -s tests -v
```

Sem essa variável, apenas o teste que requer os modelos e o vídeo é pulado.

## Mapa do projeto

| Caminho | Responsabilidade |
| --- | --- |
| `server/app.py` | API, fila de trabalhos e recuperação após interrupções |
| `server/media.py` | FFmpeg, transcrição, tradução e sincronização |
| `server/local_tts.py` e `server/voice.py` | Vozes locais, cache e integração opcional com o Google |
| `server/youtube.py` | Validação de links, fila de downloads e arquivos |
| `download_models.py` e `server/model_files.py` | Instalação e verificação dos modelos |
| `web/src/` | Interface e componentes |
| `tests/` e `web/tests/` | Testes Python e Playwright |

## Enviar uma mudança

Crie uma branch, mantenha a alteração focada e descreva no pull request como reproduzir o comportamento anterior e validar o novo. Inclua um teste de regressão quando possível. Para mudanças visuais, use capturas de uma sessão vazia ou com dados fictícios.
