# Segurança e privacidade

Para relatar uma vulnerabilidade, use o [canal privado de segurança do GitHub](https://github.com/alvessantos100/dubla/security/advisories/new). Descreva a versão, o impacto e como reproduzir o problema com dados fictícios. Não inclua credenciais nem conteúdo de terceiros.

## Uso local

- O Dubla atende em `127.0.0.1` e não autentica usuários do computador. Mantenha o serviço restrito à máquina e evite redirecionar a porta para a rede.
- O diretório `data/` pode conter vídeos, falas, legendas, prévias e registros de consumo. Proteja também suas cópias de segurança.
- A chave opcional do Google fica em `~/.config/dubla/google.key` por padrão, em texto simples com acesso restrito ao usuário. Desconectar o estúdio remove a chave salva no computador. Se houver exposição, revogue a chave no provedor.
- Atualize o FFmpeg e as dependências antes de processar mídia de fontes externas.
