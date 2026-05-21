# Assistente Virtual Jarvis

Assistente virtual em Python com interface gráfica em abas, comandos por voz/texto, síntese de voz, memória local inteligente, controle do Chrome, sistema de ferramentas com permissões e integração com Groq para conversa, visão e planejamento de ações.

## Recursos

- Interface em Tkinter com abas para Chat, Ações, Memória, Configurações, Comandos e Segurança.
- Palavra de ativação configurada como `Jarvis`.
- Conversa com IA via Groq.
- Análise de tela com modelo de visão.
- Memória local de fatos do usuário.
- Memória revisável/editável pela interface.
- Controle de sites, pesquisas, abas, rolagem e navegação no Chrome.
- Leitura e resumo da página atual do Chrome.
- Pesquisa inteligente: busca, extrai resultados e gera síntese com IA.
- Sistema de ferramentas JSON: a IA só executa ações registradas.
- Permissões por ação: segura, média, alta e crítica.
- Auditoria local em `~/jarvis_auditoria.jsonl`.
- Modos de resposta: curto, detalhado, professor, técnico, casual, programação, produtividade, estudo e leitura.
- Rotinas locais para trabalho e estudo.
- Lembretes simples por tempo relativo.
- Agenda local simples.
- Notas locais em `~/JarvisNotes`.
- Ações de arquivo em pastas permitidas: localizar, abrir, resumir, renomear e mover.
- Automação básica do navegador: clicar por texto e preencher campos.
- Interrupção de fala, calibração de microfone e seleção de microfone na interface.
- Comandos locais para data/hora, apps, volume, screenshots e ações do sistema.
- Salvamento seguro da API key via variável de ambiente ou `keyring`.

## Estrutura

- `main.py`: wrapper de compatibilidade para executar o app.
- `src/jarvis/main.py`: ponto de entrada real do pacote.
- `src/jarvis/ui/`: interface.
- `src/jarvis/core/`: assistente, roteador de intenção e utilitários de texto.
- `src/jarvis/commands/`: comandos locais.
- `src/jarvis/browser/`: controle do Chrome.
- `src/jarvis/memory/`: memória persistente.
- `src/jarvis/tools/`: ferramentas, permissões e auditoria.
- `src/jarvis/config/`: configurações e API key segura.
- `src/jarvis/dependencies.py`: importação opcional de dependências.
- `app.py`, `assistant.py`, `commands.py` etc.: wrappers de compatibilidade.
- `tests/`: testes automatizados.

## Instalação

Crie um ambiente virtual e instale as dependências:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

No Windows, se `pyaudio` falhar, tente instalar uma wheel compatível ou use:

```powershell
pip install pipwin
pipwin install pyaudio
```

## Configurando a Groq API Key

Opção recomendada:

```powershell
$env:GROQ_API_KEY="sua-chave-aqui"
python main.py
```

Também é possível colar a chave na interface. Se `keyring` estiver instalado, marque `Salvar key no cofre` para gravar no cofre do sistema. A chave não é mais salva em texto puro no arquivo JSON de configuração.

## Scripts

```powershell
.\scripts\setup.ps1
.\scripts\run.ps1
.\scripts\test.ps1
```

## Executando

```powershell
python main.py
```

Você pode usar por texto ou por voz:

- `Jarvis, que horas são?`
- `Jarvis, pesquisar Python no Google`
- `Jarvis, pesquisa Python async e resume`
- `Jarvis, pesquisa melhores notebooks e abre primeiro resultado`
- `Jarvis, ler página atual`
- `Jarvis, resumir página atual`
- `Jarvis, ler texto selecionado`
- `Jarvis, pesquisar música lo-fi no YouTube`
- `Jarvis, abrir YouTube`
- `Jarvis, analisa minha tela`
- `Jarvis, calibrar microfone`
- `Jarvis, parar de falar`
- `Jarvis, modo professor`
- `Jarvis, rotina trabalho`
- `Jarvis, me lembra em 10 minutos de beber água`
- `Jarvis, exportar histórico`
- `Jarvis, localizar arquivo contrato`
- `Jarvis, resumir arquivo notas.txt`
- `Jarvis, criar nota ideias: melhorar interface`
- `Jarvis, listar notas`
- `Jarvis, criar evento reunião em amanhã 10h`
- `Jarvis, preencher email com teste@exemplo.com`
- `Jarvis, clicar enviar`
- `Jarvis, confirmar ação`
- `Jarvis, cancelar ação`
- `Jarvis, bloquear tela`
- `Jarvis, desligar computador`
- `Jarvis, confirmar desligar`
- `Jarvis, cancelar desligamento`

## Segurança

- A API key deve ficar em `GROQ_API_KEY` ou no cofre do sistema via `keyring`.
- O assistente não fecha processos arbitrários informados por voz; só alguns nomes conhecidos são aceitos.
- Ações de alta criticidade exigem `confirmar ação`.
- Desligar e reiniciar entram no sistema de ferramentas críticas.
- O Chrome é aberto em perfil dedicado do Jarvis, sem matar sessões pessoais já abertas.
- A leitura da página atual depende do texto visível no navegador. Sites muito dinâmicos podem exigir abrir a página manualmente antes.
- Ferramentas de arquivo só operam em pastas permitidas configuradas em `src/jarvis/config/settings.py`.
- A IA nunca executa comando livre do sistema; ela precisa escolher uma ferramenta registrada.

## Testes

Os testes usam `unittest`:

```powershell
python -m unittest discover
```

Também há configuração para `ruff`, `black` e `mypy` em `pyproject.toml`, além de CI em `.github/workflows/ci.yml`.

## Limites atuais

- Integrações externas como Google Calendar, Deepgram, AssemblyAI, Tavily ou Brave Search ainda exigem API key própria.
- Gravação/transcrição contínua de reunião depende de uma API de STT ou Whisper local.
- Automação de navegador é propositalmente conservadora e pode falhar em páginas muito dinâmicas.
