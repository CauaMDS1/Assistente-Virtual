# Roadmap do projeto

Este roadmap organiza proximas melhorias por prioridade. Ele tambem serve como
base para issues e cards no GitHub Project.

## Alta prioridade

### Integracoes reais de calendario e tarefas

Conectar a agenda local com Google Calendar, Outlook Calendar ou outro provedor.

Entregas esperadas:

- Criar eventos reais em calendario externo.
- Listar proximos compromissos.
- Pedir confirmacao antes de alterar ou apagar eventos.
- Manter fallback local quando a API externa nao estiver configurada.

### Voz avancada e transcricao mais robusta

Melhorar a escuta em ambientes ruidosos e suportar transcricao mais precisa.

Entregas esperadas:

- Suporte opcional a Whisper local, Deepgram ou AssemblyAI.
- Indicador visual de escuta, processando e falando.
- Cancelamento rapido de fala e escuta.
- Historico do que foi entendido pelo microfone.

### Testes de seguranca para ferramentas criticas

Aumentar a confianca nas permissoes e nas acoes sensiveis.

Entregas esperadas:

- Testes para confirmacao e cancelamento de acoes pendentes.
- Testes para bloqueio de caminhos fora das pastas permitidas.
- Testes para auditoria de sucesso e erro.
- Testes para ferramentas criticas como desligar, reiniciar e mover arquivo.

## Media prioridade

### Interface com estados visuais melhores

Deixar o uso diario mais claro e confortavel.

Entregas esperadas:

- Status persistente: ouvindo, pensando, falando, aguardando confirmacao.
- Area de acoes recentes.
- Filtros de memoria e historico.
- Tema claro/escuro.
- Melhor organizacao dos botoes por categoria.

### Pesquisa inteligente com fontes estruturadas

Melhorar qualidade das respostas de pesquisa.

Entregas esperadas:

- Suporte opcional a Brave Search, Tavily ou SerpAPI.
- Mostrar fontes usadas na resposta.
- Botao para abrir fonte principal.
- Modo de comparacao entre resultados.

### Memoria com categorias e revisao assistida

Tornar a memoria mais util sem acumular ruido.

Entregas esperadas:

- Categorias como preferencias, projetos, pessoas e rotinas.
- Sugestao antes de memorizar fatos sensiveis.
- Tela de revisao para editar, fixar ou expirar memorias.
- Exportacao e importacao da memoria.

## Baixa prioridade

### Plugins de ferramentas

Permitir novas ferramentas sem alterar o nucleo do assistente.

Entregas esperadas:

- Pasta `plugins/` ou `src/jarvis/plugins/`.
- Manifesto simples para registrar ferramentas.
- Carregamento seguro de ferramentas locais aprovadas.

### Empacotamento para instalador

Facilitar uso fora do ambiente de desenvolvimento.

Entregas esperadas:

- Script para gerar executavel.
- Guia de instalacao para Windows.
- Configuracao inicial guiada.
- Verificacao de dependencias na primeira execucao.

### Observabilidade local

Facilitar diagnostico de erros.

Entregas esperadas:

- Logs rotativos.
- Tela de diagnostico.
- Exportacao de pacote de suporte sem chaves ou dados sensiveis.
