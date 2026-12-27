# Guia de uso do Dubla

[Instalação](../README.md#instalação) · [Desenvolvimento](../CONTRIBUTING.md)

## Usar o estúdio

1. Abra [o estúdio](http://127.0.0.1:8731) neste computador. Se o serviço estiver parado, execute `./abrir.sh` na pasta do projeto. Para acompanhar o servidor no terminal, use `./iniciar.sh`. Nesse caso, Ctrl+C encerra o servidor.
2. Selecione um vídeo em inglês em MP4, MOV, WebM ou MKV, de até 2 GB e 2 horas. O navegador pode não conseguir pré-visualizar alguns codecs. O FFmpeg faz a leitura separadamente.
3. Ouça Dora, Alex ou Santa pelo botão ao lado do nome. Escolha **Vídeo MP4** para obter também o áudio ou **Áudio MP3** para evitar processar a imagem.
4. Clique em **Iniciar dublagem**. O Whisper reconhece o inglês e o OPUS-MT traduz as frases. Na revisão, os horários permitem ouvir os trechos originais. Edite a tradução, salve ou baixe as legendas SRT. Apagar o texto de um trecho silencia aquela fala.
5. Clique em **Gerar dublagem** e aguarde a exportação. O processamento usa a CPU, pode demorar mais que a duração do vídeo e continua em segundo plano enquanto o servidor estiver aberto. Acompanhe pela aba **Histórico**.

O estúdio usa uma voz por vídeo. A faixa original é substituída integralmente, inclusive música e ruídos. A fala começa no horário detectado. Se o português ficar longo demais, o áudio é acelerado para caber antes da fala seguinte. Trechos mais curtos costumam soar mais naturais. A sincronização não altera a boca dos participantes.

## Continuidade do processamento

Em sistemas com systemd, `./abrir.sh` inicia um serviço de usuário que permanece ativo quando você fecha o navegador. Ele reinicia após falhas e termina quando a sessão do usuário se encerra. Depois de reiniciar o computador, abra o Dubla novamente.

| Tarefa | Comando |
| --- | --- |
| Iniciar o serviço e abrir o navegador | `./abrir.sh` |
| Iniciar apenas o serviço | `./servico.sh` |
| Consultar o estado do serviço | `systemctl --user status dubla-studio.service` |
| Encerrar o serviço | `systemctl --user stop dubla-studio.service` |

O servidor identifica trabalhos locais interrompidos na inicialização, reaproveita o áudio completo se disponível e reinicia a etapa pendente. O reconhecimento e a tradução podem recomeçar. Na geração da voz, o estúdio reaproveita trechos já convertidos. Uma geração interrompida que use a integração online volta à revisão para evitar novas cobranças sem confirmação.

## Baixar do YouTube

1. Abra [a aba YouTube](http://127.0.0.1:8731/#youtube) e cole o endereço de um vídeo que você tem autorização para baixar. O app aceita links de vídeo, links youtu.be e Shorts. Se o endereço também mencionar uma playlist, só o vídeo indicado será processado.
2. Escolha a resolução máxima entre 360p, 480p, 720p e 1080p e clique em **Baixar vídeo**. O padrão é 720p. A resolução efetiva pode ser menor se o YouTube não oferecer aquela opção em MP4. Cada vídeo pode ter até 2 horas e 2 GB.
3. Acompanhe o progresso em **Downloads**. O navegador tenta salvar o arquivo automaticamente quando ele fica pronto. Se fechar a aba antes do fim ou o navegador bloquear o download, abra a aba novamente e clique em **Salvar MP4**. Clique no título para assistir.
4. Para traduzir um vídeo falado em inglês, clique em **Dublar**. Na revisão, escolha a voz e o formato de saída. A dublagem usa uma referência local ao vídeo e não exige um novo download.
5. A lixeira remove a cópia da lista de downloads. Os arquivos que você salvou pelo navegador e as dublagens já iniciadas ficam preservados.

A importação usa a internet e o [yt-dlp](https://github.com/yt-dlp/yt-dlp), com [Deno](https://deno.com/) instalado no projeto e FFmpeg. Não lê cookies do Chrome. Vídeos privados, restritos, bloqueados ou que exigem login e transmissões ainda ao vivo não são suportados. O YouTube pode recusar uma solicitação. O processamento de voz local e o envio de arquivos pelo Estúdio continuam disponíveis offline.

As cópias ficam em `data/youtube`. O instalador configura o Deno automaticamente. Se uma mudança na plataforma exigir atualização, use `.venv/bin/python -m pip install --upgrade "yt-dlp[default]"` e reinicie o serviço.

## Privacidade e armazenamento

O serviço escuta apenas em 127.0.0.1. Mantenha o computador em uso pessoal. O estúdio não implementa autenticação entre usuários da máquina. As cópias de vídeos, falas, legendas e arquivos exportados ficam em `data/jobs`. Exclua os itens pelo histórico para liberar espaço. A exclusão de um item não modifica o arquivo de origem selecionado no computador.

O modo local usa as vozes do Kokoro, os modelos em `data/models`, as prévias em `data/previews` e as fontes empacotadas na interface. Não exige cartão, cadastro, chave ou pagamento por minuto. Não há franquia mensal local. Há consumo de energia, memória e disco.

## Google Cloud opcional

A engrenagem abre a configuração opcional. Somente após conectar o Google ficam disponíveis outras vozes, com prévias públicas remotas. O app precisa da Cloud Text-to-Speech API com faturamento ativo. Restrinja a chave à API de voz e insira-a apenas no estúdio. Por padrão, a chave é armazenada em texto simples fora do projeto em `~/.config/dubla/google.key`, com permissão exclusiva para o usuário. Também é possível definir `GOOGLE_TTS_API_KEY` no ambiente. Desconectar remove a cópia local, sem revogar a chave no Google.

Ao escolher uma voz do Google, o app pede confirmação antes de enviar o texto em português. O serviço pode cobrar excedentes. O contador do aplicativo limita o uso mensal nesta instalação a 900 mil caracteres de Chirp 3 HD e 3,6 milhões de WaveNet, como precaução. Confira as [condições e os preços do Google](https://cloud.google.com/text-to-speech/pricing) antes de conectar a sua conta. Não apague `data/usage.db` se usar o serviço. Indique o consumo externo em **Franquia**. O contador registra solicitações antes do envio, inclusive se falharem, e reaproveita falas já sintetizadas no mesmo trabalho. Não consulta a fatura do Google nem impede cobranças de outras aplicações.

## Solução de problemas

| Sintoma | O que fazer |
| --- | --- |
| O navegador mostra “O estúdio não respondeu” | Confira se o servidor está em execução. Se ele estiver parado, abra um terminal na pasta do projeto e rode `./iniciar.sh`. Volte ao Histórico quando a página responder. |
| A abertura em segundo plano demorou demais | A primeira instalação pode exceder o tempo de espera do navegador. Confira `systemctl --user status dubla-studio.service` antes de iniciar outro processo. |
| O download dos modelos parou | Verifique a conexão e o espaço em disco. Rode `./iniciar.sh --setup` novamente. Arquivos já concluídos serão reaproveitados. |
| Uma frase foi traduzida com o sentido errado | Na revisão, clique no horário para ouvir a fala original e ajuste o português antes de gerar a voz. |
| O vídeo demora para avançar | A transcrição e a síntese usam CPU. Consulte o Histórico e confira os registros do serviço para distinguir processamento de uma interrupção. |

Para ler as últimas mensagens do serviço de usuário, execute `journalctl --user -u dubla-studio.service -n 50`. Sem systemd, o iniciador usa `data/dubla.log`. Remova nomes de arquivos, links, identificadores e chaves antes de compartilhar mensagens.
