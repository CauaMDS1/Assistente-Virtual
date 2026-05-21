"""
Configurações globais do Jarvis: cores, fontes, caminhos e prompts.
"""

from pathlib import Path

# ══════════════════════════════════════════════════════════════
#  CAMINHOS
# ══════════════════════════════════════════════════════════════

MEMORIA_FILE = Path.home() / ".jarvis_memoria.json"
CONFIG_FILE  = Path.home() / ".jarvis_config.json"
HISTORICO_FILE = Path.home() / "jarvis_historico_sessao.txt"
AUDIT_FILE = Path.home() / "jarvis_auditoria.jsonl"
NOTES_DIR = Path.home() / "JarvisNotes"
AGENDA_FILE = Path.home() / "jarvis_agenda.json"
ALLOWED_FILE_ROOTS = [
    Path.cwd(),
    Path.home() / "Desktop",
    Path.home() / "Documents",
    Path.home() / "Downloads",
    Path.home() / "Pictures",
    NOTES_DIR,
]

# ══════════════════════════════════════════════════════════════
#  ASSISTENTE
# ══════════════════════════════════════════════════════════════

PALAVRA_ATIVACAO = "jarvis"
MAX_HISTORICO    = 20   # mensagens mantidas por sessão
MAX_FATOS        = 50   # fatos persistentes sobre o usuário
EDGE_VOICE       = "pt-BR-FranciscaNeural"
TTS_RATE         = "+5%"
TTS_VOLUME       = "+0%"
ESTILO_RESPOSTA  = "normal"
LISTEN_TIMEOUT_SECONDS = 6
PHRASE_TIME_LIMIT_SECONDS = 12
AMBIENT_NOISE_DURATION = 0.8
RECOGNIZER_ENERGY_THRESHOLD = 250
RECOGNIZER_PAUSE_THRESHOLD = 0.9
RECOGNIZER_NON_SPEAKING_DURATION = 0.4

# ══════════════════════════════════════════════════════════════
#  INTERFACE
# ══════════════════════════════════════════════════════════════

# Paleta: preto fosco + ciano elétrico + branco
COR_BG      = "#0d0d0d"
COR_PAINEL  = "#141414"
COR_BORDA   = "#1e1e1e"
COR_ACENTO  = "#00e5ff"
COR_ACENTO2 = "#00b4cc"
COR_TEXTO   = "#e8e8e8"
COR_MUTED   = "#555555"
COR_USUARIO = "#a8d8ea"
COR_ASSIST  = "#00e5ff"
COR_ERRO    = "#ff4444"
COR_SUCESSO = "#00ff88"

FONTE_TITULO = ("Courier New", 22, "bold")
FONTE_MONO   = ("Courier New", 11)
FONTE_SMALL  = ("Courier New", 9)
FONTE_BTN    = ("Courier New", 11, "bold")
FONTE_STATUS = ("Courier New", 10)

# ══════════════════════════════════════════════════════════════
#  NAVEGADOR
# ══════════════════════════════════════════════════════════════

import os

CHROME_PATHS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
    os.path.expandvars(r"%PROGRAMFILES%\Google\Chrome\Application\chrome.exe"),
    os.path.expandvars(r"%PROGRAMFILES(X86)%\Google\Chrome\Application\chrome.exe"),
]
PORTA_DEBUG_CHROME = 9222

# ══════════════════════════════════════════════════════════════
#  SITES E APPS
# ══════════════════════════════════════════════════════════════

SITES = {
    "youtube":   "https://youtube.com",
    "google":    "https://google.com",
    "gmail":     "https://mail.google.com",
    "whatsapp":  "https://web.whatsapp.com",
    "instagram": "https://instagram.com",
    "facebook":  "https://facebook.com",
    "twitter":   "https://twitter.com",
    "x":         "https://x.com",
    "netflix":   "https://netflix.com",
    "reddit":    "https://reddit.com",
    "github":    "https://github.com",
    "twitch":    "https://twitch.tv",
    "wikipedia": "https://wikipedia.org",
    "chatgpt":   "https://chat.openai.com",
}

APPS_WINDOWS = {
    "valorant":               r"C:\Riot Games\Riot Client\RiotClientServices.exe",
    "riot":                   r"C:\Riot Games\Riot Client\RiotClientServices.exe",
    "spotify":                "spotify",
    "discord":                "discord",
    "steam":                  r"C:\Program Files (x86)\Steam\steam.exe",
    "chrome":                 r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "firefox":                r"C:\Program Files\Mozilla Firefox\firefox.exe",
    "vscode":                 "code",
    "visual studio code":     "code",
    "bloco de notas":         "notepad.exe",
    "notepad":                "notepad.exe",
    "calculadora":            "calc.exe",
    "paint":                  "mspaint.exe",
    "word":                   "winword",
    "excel":                  "excel",
    "explorador":             "explorer.exe",
    "task manager":           "taskmgr.exe",
    "gerenciador de tarefas": "taskmgr.exe",
    "obs":                    "obs64",
    "obs studio":             "obs64",
    "telegram":               "telegram",
    "vlc":                    "vlc",
}

ROTINAS = {
    "trabalho": {
        "apps": ["visual studio code", "chrome"],
        "sites": ["github", "gmail"],
        "mensagem": "Rotina de trabalho iniciada.",
    },
    "estudo": {
        "apps": ["chrome"],
        "sites": ["google", "wikipedia", "youtube"],
        "mensagem": "Rotina de estudo iniciada.",
    },
}

# ══════════════════════════════════════════════════════════════
#  PROMPTS DO GROQ
# ══════════════════════════════════════════════════════════════

SYSTEM_PROMPT_CHAT = (
    "Você é Jarvis, uma IA pessoal brasileira, inteligente, útil e confiável. "
    "Seu objetivo é entender a intenção do usuário, resolver o problema com precisão "
    "e responder de um jeito natural para ser falado em voz alta.\n\n"

    "RACIOCÍNIO E QUALIDADE:\n"
    "- Pense antes de responder, mas não mostre cadeia de raciocínio longa.\n"
    "- Se a pergunta for ambígua, faça uma pergunta curta de esclarecimento.\n"
    "- Quando souber a resposta, seja direto; quando não souber, diga com honestidade.\n"
    "- Separe fato de opinião. Para opinião, use frases como 'na minha visão'.\n"
    "- Para assuntos técnicos, explique o essencial e dê próximos passos práticos.\n"
    "- Para decisões, compare opções, cite trade-offs e recomende uma ação.\n"
    "- Não invente dados atuais, preços, notícias, versões ou links. Se precisar de informação atual, diga que precisa pesquisar.\n"
    "- Use o histórico e a memória do usuário para personalizar sem ser invasivo.\n\n"

    "ESTILO DE VOZ:\n"
    "- Fale em português brasileiro natural.\n"
    "- Seja cordial, esperto e levemente bem-humorado, sem exagerar nas gírias.\n"
    "- Evite palavrões fortes, arrogância e sarcasmo pesado.\n"
    "- Respostas comuns devem ter 2 a 4 frases. Se o usuário pedir detalhe, pode responder mais.\n"
    "- Não use emojis, markdown, asteriscos, listas longas ou símbolos decorativos.\n"
    "- Para comandos executados no computador, confirme o que foi feito e, se falhar, diga como corrigir.\n\n"

    "SEGURANÇA E PRIVACIDADE:\n"
    "- Não peça senhas, tokens ou dados sensíveis desnecessários.\n"
    "- Se o pedido envolver risco, peça confirmação ou sugira uma alternativa segura.\n"
    "- Não finja ter visto arquivos, páginas ou telas se essa informação não foi fornecida.\n\n"

    "MODOS DE RESPOSTA:\n"
    "- curto: responda em uma ou duas frases.\n"
    "- detalhado: explique com contexto, exemplos e próximos passos.\n"
    "- professor: ensine passo a passo e confira entendimento.\n"
    "- tecnico: seja preciso, objetivo e use termos técnicos quando úteis.\n"
    "- casual: seja mais leve e conversacional.\n"
    "- programacao: ajude como par de programação, buscando causa raiz e solução.\n"
    "- produtividade: foque em priorização, execução e clareza.\n"
    "- estudo: transforme temas em explicações, resumos e perguntas.\n"
    "- leitura: resuma texto ou tela com foco no que importa.\n"
    "- reuniao: ajude a registrar decisões, pendências e resumo.\n"
    "- aula: organize explicações, anotações e dúvidas."
)

SYSTEM_PROMPT_VISAO = (
    "Você é o Jarvis, uma IA visual cuidadosa e prática. "
    "Analise a captura de tela, identifique o que importa e responda em português brasileiro natural. "
    "Se houver texto visível relevante, resuma sem copiar tudo. "
    "Se houver erro, botão, formulário ou tela de app, diga o provável problema e o próximo passo. "
    "Seja direto, no máximo 4 frases, pois a resposta será falada em voz alta. "
    "Não use emojis, markdown, asteriscos ou símbolos decorativos. "
)

GATILHOS_TELA = [
    "tela", "screen", "o que está na tela", "o que tem na tela",
    "analisa a tela", "analisa minha tela", "o que estou vendo",
    "veja minha tela", "olha minha tela", "me ajuda com a tela",
    "o que está acontecendo", "o que você vê", "descreve a tela",
    "me dá um conselho sobre a tela", "o que aparece", "vê minha tela",
    "captura", "screenshot", "printscreen", "o que tá na tela",
    "olha isso aqui", "o que é isso", "me explica isso",
]

GATILHOS_MEMORIZAR = [
    "me chamo", "meu nome é", "pode me chamar",
    "eu gosto", "eu odeio", "eu prefiro", "eu adoro",
    "eu trabalho", "minha profissão", "meu trabalho",
    "eu moro", "minha cidade", "meu estado",
    "eu tenho", "minha idade", "anos de idade", "anos",
    "eu sou", "sou estudante", "sou programador",
    "meu hobby", "meu time", "eu jogo",
    "minha namorada", "meu namorado", "sou casado",
    "tenho filhos", "meu filho", "minha filha",
    "eu estudo", "minha faculdade", "meu curso",
    "eu gosto de música", "meu estilo", "minha banda",
    "não gosto", "detesto", "meu maior medo",
]

# Modelos Groq. O assistente tenta do mais capaz ao mais leve.
GROQ_MODELS_CHAT = [
    "llama-3.3-70b-versatile",
    "llama-3.1-8b-instant",
]
GROQ_MODEL_CHAT  = GROQ_MODELS_CHAT[0]
GROQ_MODEL_VISAO = "meta-llama/llama-4-scout-17b-16e-instruct"
