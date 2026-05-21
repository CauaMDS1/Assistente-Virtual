# Cards sugeridos para o GitHub Project

O conector atual conseguiu ler o repositorio, mas nao teve permissao para criar
issues automaticamente. Este arquivo deixa os cards prontos para copiar para o
GitHub Project ou transformar em issues quando a permissao estiver liberada.

## [Alta] Integrar calendario e tarefas reais

Objetivo: conectar a agenda local do Jarvis com um provedor real, como Google
Calendar, Outlook Calendar ou alternativa gratuita.

Entregas:

- Criar eventos reais em calendario externo.
- Listar proximos compromissos.
- Pedir confirmacao antes de alterar ou apagar eventos.
- Manter fallback local quando a API externa nao estiver configurada.

## [Alta] Melhorar voz, escuta e transcricao

Objetivo: melhorar a escuta em ambientes ruidosos e tornar a fala/transcricao
mais confiavel.

Entregas:

- Suporte opcional a Whisper local, Deepgram ou AssemblyAI.
- Indicador visual de ouvindo, processando e falando.
- Cancelamento rapido de fala e escuta.
- Historico do que foi entendido pelo microfone.

## [Alta] Ampliar testes de seguranca das ferramentas

Objetivo: aumentar a confianca no sistema de ferramentas, permissoes e auditoria.

Entregas:

- Testes para confirmacao e cancelamento de acoes pendentes.
- Testes para bloqueio de caminhos fora das pastas permitidas.
- Testes para auditoria de sucesso e erro.
- Testes para ferramentas criticas como desligar, reiniciar e mover arquivo.

## [Media] Evoluir display e estados visuais da interface

Objetivo: deixar a interface mais clara durante o uso diario.

Entregas:

- Status persistente: ouvindo, pensando, falando e aguardando confirmacao.
- Area de acoes recentes.
- Filtros de memoria e historico.
- Tema claro/escuro.
- Melhor organizacao dos botoes por categoria.

## [Media] Pesquisa inteligente com fontes estruturadas

Objetivo: melhorar qualidade, rastreabilidade e confianca das respostas de
pesquisa.

Entregas:

- Suporte opcional a Brave Search, Tavily ou SerpAPI.
- Mostrar fontes usadas na resposta.
- Botao para abrir fonte principal.
- Modo de comparacao entre resultados.

## [Media] Memoria com categorias e revisao assistida

Objetivo: tornar a memoria mais util sem acumular ruido.

Entregas:

- Categorias como preferencias, projetos, pessoas e rotinas.
- Sugestao antes de memorizar fatos sensiveis.
- Tela de revisao para editar, fixar ou expirar memorias.
- Exportacao e importacao da memoria.

## [Baixa] Sistema de plugins para ferramentas

Objetivo: permitir novas ferramentas sem alterar o nucleo do assistente.

Entregas:

- Pasta `plugins/` ou `src/jarvis/plugins/`.
- Manifesto simples para registrar ferramentas.
- Carregamento seguro de ferramentas locais aprovadas.

## [Baixa] Empacotamento e observabilidade local

Objetivo: facilitar instalacao, diagnostico e suporte.

Entregas:

- Script para gerar executavel.
- Guia de instalacao para Windows.
- Configuracao inicial guiada.
- Logs rotativos.
- Tela de diagnostico.
- Exportacao de pacote de suporte sem chaves ou dados sensiveis.
