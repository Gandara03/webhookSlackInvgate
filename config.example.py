# Archivo de configuración de ejemplo para el servidor webhook
# Copia este archivo como 'config.py' y reemplaza los valores con tus credenciales reales

# Token de autenticación para la API de Slack
# Obtén tu token desde: https://api.slack.com/apps
SLACK_USER_TOKEN = 'xoxp-tu-token-aqui'

# Credenciales para la API de InvGate
# Obtén estas credenciales desde tu panel de administración de InvGate
INVGATE_CLIENT_ID = "tu-client-id-aqui"
INVGATE_CLIENT_SECRET = "tu-client-secret-aqui"
INVGATE_API_BASE = "https://tu-dominio.invgate.net/public-api/v2"

# Configuración del servidor
HOST = '0.0.0.0'
PORT = 3000

# Configuración de ngrok (opcional)
NGROK_URL = "tu-url-ngrok-aqui"  # Solo si usas ngrok 