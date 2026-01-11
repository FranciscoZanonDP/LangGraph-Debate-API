"""
Constantes centralizadas del sistema de debate.
Evita magic numbers y strings hardcodeados.
"""

# Configuración de retry
MAX_RETRIES = 3

# Validación de contenido
MIN_RESPONSE_LENGTH = 5
MIN_VERDICT_LENGTH = 150

# Configuración del debate
MAX_TURNS = 4
SEPARATOR_WIDTH = 60

# Configuración del LLM
DEFAULT_TEMPERATURE = 0.7
DEFAULT_MODEL = "gemini-2.5-flash-lite"

# Tema por defecto
DEFAULT_TOPIC = "Deberíamos permitir que las IAs tengan derechos legales como los humanos"

# Mensaje inicial
INITIAL_MESSAGE = "Presenten sus argumentos iniciales."

# Validación de input del usuario
MAX_TOPIC_LENGTH = 500
MIN_TOPIC_LENGTH = 3

# Marcadores del debate (para filtrado)
DEBATE_MARKERS = ['🟢 OPTIMISTA:', '🔴 ESCÉPTICO:', 'OPTIMISTA:', 'ESCÉPTICO:']

# Keywords para filtrar instrucciones del sistema (utils.py)
SKIP_KEYWORDS = [
    '**Tu turno',
    '**Instrucciones',
    'Instrucciones para tu respuesta',
    'Eres el',
    'Tu rol es',
    'Sé breve',
    'Usa emojis',
    'NUNCA respondas',
    'Siempre proporciona',
    'Responde directamente',
    'Tu respuesta:'
]