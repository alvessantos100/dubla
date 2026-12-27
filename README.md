<div align="center">
  <img src="web/public/mark.svg" width="60" height="60" alt="">
  <h1>Dubla</h1>
  <p><strong>Transforme vídeos em inglês em narrações em português do Brasil.</strong></p>
  <p>Revise cada fala, escolha uma voz e exporte o resultado no seu computador.</p>

  [![CI](https://github.com/alvessantos100/dubla/actions/workflows/ci.yml/badge.svg)](https://github.com/alvessantos100/dubla/actions/workflows/ci.yml)
  [![Licença MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-6945ee)](LICENSE)
  [![Python 3.12](https://img.shields.io/badge/Python-3.12-3572a5)](CONTRIBUTING.md)

  [Instalação](#instalação) · [Guia de uso](docs/guia.md) · [Desenvolvimento](CONTRIBUTING.md) · [Versões](https://github.com/alvessantos100/dubla/releases)
</div>

O Dubla roda na CPU e abre no navegador. Depois da instalação, a transcrição, a tradução e as três vozes locais funcionam **sem internet, sem cadastro e sem custo por minuto**.

![Estúdio do Dubla com seleção de vídeo, voz local em português brasileiro e opções de saída MP4 e MP3](docs/assets/studio.png)

## Como funciona

1. **Importe um vídeo** em MP4, MOV, MKV ou WebM. Também é possível baixar um vídeo público autorizado pela aba YouTube.
2. **Revise as falas** lado a lado com o inglês original. Clique no horário para ouvir uma frase, corrija a tradução ou deixe o campo vazio para silenciá-la.
3. **Escolha Dora, Alex ou Santa** e gere o MP4 dublado ou apenas o MP3. As legendas em SRT podem ser salvas já na revisão.

O histórico guarda os trabalhos no computador. Se o servidor parar, o Dubla tenta retomar as tarefas locais na próxima inicialização.

<details>
<summary>Ver um exemplo de tradução do teste offline</summary>

| Início | Inglês | Português brasileiro |
| --- | --- | --- |
| 00:00,000 | Welcome to the studio. | Bem-vindo ao estúdio. |
| 00:01,920 | Today we are going to learn how to record a video. | Hoje vamos aprender a gravar um vídeo. |
| 00:05,240 | First, check your microphone and press the red button. | Primeiro, verifique o microfone e pressione o botão vermelho. |

</details>

## Instalação

O ambiente de referência é o Ubuntu 24.04 em x86-64, com Python 3.12 e Node.js 22. Você pode usar apenas a CPU. Reserve alguns gigabytes livres para as dependências e os modelos, além do espaço dos seus vídeos.

Instale o [Node.js com npm](https://nodejs.org/) e execute os comandos abaixo no terminal.

```bash
sudo apt update
sudo apt install -y git python3-venv ffmpeg curl xdg-utils
git clone https://github.com/alvessantos100/dubla.git
cd dubla
./iniciar.sh
```

Na primeira execução, o instalador cria o ambiente Python, compila a interface e baixa os modelos públicos. Essa etapa precisa de internet e pode levar alguns minutos. Os arquivos de modelo ocupam cerca de 1,2 GB após a conversão.

Abra **[127.0.0.1:8731](http://127.0.0.1:8731)** e mantenha o terminal aberto. Encerre com `Ctrl+C`. Em um desktop Linux, use `./abrir.sh` nas próximas vezes para iniciar em segundo plano e abrir o navegador.

## O que esperar do resultado

| Recurso | Comportamento |
| --- | --- |
| Entrada | Inglês, até 2 GB e 2 horas por vídeo, resolução de até 4K |
| Narração | Uma voz por vídeo, com início alinhado ao horário de cada fala |
| Áudio original | A dublagem substitui a faixa inteira, incluindo música e sons de fundo |
| Imagem | A boca dos participantes permanece como no vídeo original |
| Tempo de processamento | Varia conforme a CPU e pode superar a duração do vídeo |

Se uma fala soar acelerada, encurte o texto em português na revisão para que caiba no intervalo.

## Privacidade e serviços opcionais

O estúdio escuta em `127.0.0.1` e foi projetado para uso pessoal. Vídeos, traduções e exportações ficam em `data/`. Mantenha essa pasta privada e evite expor a porta do servidor na rede.

- **YouTube** usa a internet para importar vídeos autorizados, com resolução máxima selecionável até 1080p. Também aceita Shorts. Não usa os cookies do navegador.
- **Google Cloud** oferece vozes adicionais se você configurar uma chave. A síntese envia o texto traduzido ao serviço e pode gerar cobranças. Para trabalhar offline, mantenha uma voz do Kokoro.

Consulte o [guia de uso](docs/guia.md) para gerenciar o histórico, liberar espaço, configurar serviços opcionais e resolver problemas.

## Por dentro do Dubla

| Etapa | Tecnologia |
| --- | --- |
| Interface | React, TypeScript, shadcn/ui e Tailwind CSS |
| Servidor e mídia | FastAPI e FFmpeg |
| Reconhecimento de fala | faster-whisper com Whisper small.en |
| Tradução | OPUS-MT en-pt com CTranslate2 INT8 e variante brasileira `pob` |
| Voz local | Kokoro-82M em ONNX, Misaki e eSpeak NG |
| Importação de vídeos | yt-dlp e Deno |

## Contribuições e licença

Veja [como desenvolver e testar](CONTRIBUTING.md) e [como relatar problemas de segurança](SECURITY.md).

O código próprio do Dubla usa a [licença MIT](LICENSE). Modelos, componentes e ferramentas de terceiros mantêm suas [licenças e atribuições](THIRD_PARTY_NOTICES.md).
