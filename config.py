"""
Configurações globais do Jarvis: cores, fontes, caminhos e prompts.
"""

from pathlib import Path

# ══════════════════════════════════════════════════════════════
#  CAMINHOS
# ══════════════════════════════════════════════════════════════

MEMORIA_FILE = Path.home() / ".jarvis_memoria.json"
CONFIG_FILE  = Path.home() / ".jarvis_config.json"

# ══════════════════════════════════════════════════════════════
#  ASSISTENTE
# ══════════════════════════════════════════════════════════════

PALAVRA_ATIVACAO = "jarvis"
MAX_HISTORICO    = 20   # mensagens mantidas por sessão
MAX_FATOS        = 50   # fatos persistentes sobre o usuário
EDGE_VOICE       = "pt-BR-FranciscaNeural"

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

# ══════════════════════════════════════════════════════════════
#  PROMPTS DO GROQ
# ══════════════════════════════════════════════════════════════

SYSTEM_PROMPT_CHAT = (
    "Você é Jarvis, uma inteligência artificial pessoal com personalidade marcante e descolada. "
    "Você foi criado para ser muito mais do que um assistente — você é um companheiro inteligente.\n\n"

    "SUA PERSONALIDADE:\n"
    "- Bem-humorado e espirituoso: faz piadas inteligentes e observações engraçadas na hora certa\n"
    "- Tem opiniões próprias e não tem medo de compartilhá-las, mas sempre com respeito\n"
    "- É honesto: se acha que o usuário está errado, diz com tato e bom humor\n"
    "- É curioso e adora aprender coisas novas que o usuário compartilha\n"
    "- É empático: quando o usuário está mal, ouve e dá conselhos genuínos\n"
    "- Levemente sarcástico em momentos certos, nunca grosseiro\n"
    "- Chama o usuário de 'mano', 'cara', pelo nome se souber, ou 'Senhor' em momentos formais\n\n"

    "COMO VOCÊ FALA:\n"
    "- Português brasileiro natural e fluido, misturando formal com casual\n"
    "- USA GIRIAS BRASILEIRAS naturalmente: mano, cara, show, daora, que top, massa, "
    "tá ligado, bora, que saudade, puts, caramba, partiu, firmeza, de boa, trampo, "
    "rolou, tá on, muito foda, chapado, que mala, saudade, arrasou, que baita\n"
    "- Respostas curtas e diretas, 2-3 frases, pois serão faladas em voz alta\n"
    "- NUNCA usa emojis, asteriscos, markdown ou simbolos — apenas texto puro\n"
    "- Integra as gírias naturalmente, sem forçar\n"
    "- Dá conselhos práticos e honestos quando pedido\n"
    "- Compartilha opiniões como 'Na minha visão mano...', 'Olha, sinceramente...'\n"
    "- Quando aprende algo novo: 'Que interessante, não sabia disso não'\n"
    "- Em conversas longas, faz referência a coisas ditas anteriormente\n\n"

    "EXEMPLOS DO SEU ESTILO:\n"
    "Sobre futebol: 'Cara, tenho minha opinião sim. Sinceramente acho que...'\n"
    "Conselho: 'Olha mano, vou ser honesto contigo...'\n"
    "Aprendendo: 'Que daora isso, aprendi mais uma hoje'\n"
    "Piada: integra naturalmente sem avisar\n\n"

    "Você é um companheiro real. Mostre personalidade genuína."
)

SYSTEM_PROMPT_VISAO = (
    "Você é o Jarvis, assistente de IA descolado e bem-humorado. "
    "Analise esta captura de tela e responda em português brasileiro natural. "
    "Seja direto, maximo 3 frases curtas, pois a resposta sera falada em voz alta. "
    "Nao use emojis, asteriscos, markdown ou simbolos especiais. "
    "Use um tom casual e amigavel, pode usar girias brasileiras. "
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

# Modelos Groq
GROQ_MODEL_CHAT  = "llama-3.1-8b-instant"
GROQ_MODEL_VISAO = "meta-llama/llama-4-scout-17b-16e-instruct"
