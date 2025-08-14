# webhookSlackInvgate

# 🚀 Servidor Webhook para Integración Slack-InvGate

Un servidor webhook robusto que integra el sistema de tickets de InvGate con Slack, permitiendo notificaciones automáticas y gestión de assets en tiempo real.

## 📋 Características

- **Notificaciones automáticas de tickets** a usuarios de Slack
- **Sistema de aprobación** con notificaciones a managers
- **Gestión automática de assets** (computadoras) en InvGate
- **API REST completa** con endpoints de testing y monitoreo
- **Logging detallado** con rotación automática de archivos
- **Integración con ngrok** para desarrollo y testing
- **Dockerizado** para fácil despliegue

## 🏗️ Arquitectura

El servidor está construido con Flask y proporciona los siguientes endpoints principales:

- `/inv-gate-webhook` - Recibe notificaciones de tickets nuevos
- `/approval-webhook` - Maneja solicitudes de aprobación
- `/asset-webhook` - Gestiona cambios en assets de computadoras
- `/api-status` - Verifica el estado de la conexión con InvGate
- Múltiples endpoints de testing y debugging

## 🚀 Instalación

### Prerrequisitos

- Python 3.9 o superior
- Docker (opcional)
- Cuenta en Slack con permisos de API
- Acceso a la API de InvGate

### Instalación Local

1. **Clona el repositorio:**
```bash
git clone https://github.com/tu-usuario/Webhook.git
cd Webhook
```

2. **Crea un entorno virtual:**
```bash
python -m venv venv
source venv/bin/activate  # En Windows: venv\Scripts\activate
```

3. **Instala las dependencias:**
```bash
pip install -r requirements.txt
```

4. **Configura las credenciales:**
```bash
cp config.example.py config.py
# Edita config.py con tus credenciales reales
```

5. **Ejecuta el servidor:**
```bash
python webhook_server.py
```

### Instalación con Docker

1. **Construye la imagen:**
```bash
docker build -t webhook-server .
```

2. **Ejecuta el contenedor:**
```bash
docker run -p 3000:3000 -v $(pwd)/logs:/app/logs webhook-server
```

## ⚙️ Configuración

### Credenciales de Slack

1. Ve a [https://api.slack.com/apps](https://api.slack.com/apps)
2. Crea una nueva aplicación
3. En "OAuth & Permissions", agrega los scopes:
   - `users:read`
   - `chat:write`
   - `users:read.email`
4. Instala la aplicación en tu workspace
5. Copia el "User OAuth Token" (comienza con `xoxp-`)

### Credenciales de InvGate

1. Accede a tu panel de administración de InvGate
2. Ve a "API" o "Integraciones"
3. Crea una nueva aplicación OAuth 2.0
4. Copia el Client ID y Client Secret
5. Anota la URL base de tu API

### Archivo de Configuración

Copia `config.example.py` como `config.py` y actualiza los valores:

```python
# Token de Slack
SLACK_USER_TOKEN = 'xoxp-tu-token-real-aqui'

# Credenciales de InvGate
INVGATE_CLIENT_ID = "tu-client-id-real"
INVGATE_CLIENT_SECRET = "tu-client-secret-real"
INVGATE_API_BASE = "https://tu-dominio.invgate.net/public-api/v2"
```

## 🔧 Uso

### Endpoints Principales

#### 1. Webhook de Tickets (`/inv-gate-webhook`)
Recibe notificaciones de tickets nuevos y envía mensajes a Slack.

**Payload esperado:**
```json
{
    "user_email": "usuario@empresa.com",
    "ticket_subject": "Asunto del ticket",
    "ticket_url": "123"
}
```

#### 2. Webhook de Aprobación (`/approval-webhook`)
Maneja solicitudes que requieren aprobación.

**Payload esperado:**
```json
{
    "manager_id": "456",
    "ticket_subject": "Solicitud de aprobación",
    "client_name": "Nombre del cliente",
    "ticket_url": "789"
}
```

#### 3. Webhook de Assets (`/asset-webhook`)
Gestiona cambios en computadoras y asigna automáticamente el propietario.

**Payload esperado:**
```json
{
    "asset_id": "101",
    "asset_name": "PC-EMPLEADO-001",
    "last_logged_user": "bidcom\\usuario"
}
```

### Endpoints de Testing

- `/test-user-lookup/<user_id>` - Prueba la búsqueda de usuarios
- `/test-asset-assignment` - Prueba la asignación de assets
- `/test-username-extraction/<domain_user>` - Prueba la extracción de usernames
- `/list-assets` - Lista todos los assets disponibles
- `/get-asset/<asset_id>` - Obtiene información de un asset específico

## 📊 Monitoreo

### Logs

Los logs se almacenan en el directorio `logs/` con rotación automática:
- `webhook.log` - Log principal de la aplicación
- Los archivos se rotan cuando alcanzan 10KB

### Estado de la API

Usa `/api-status` para verificar la conexión con InvGate:

```bash
curl http://localhost:3000/api-status
```

## 🐛 Troubleshooting

### Problemas Comunes

1. **Error de autenticación de Slack:**
   - Verifica que tu token sea válido
   - Asegúrate de que la aplicación tenga los scopes correctos

2. **Error de conexión con InvGate:**
   - Verifica las credenciales OAuth 2.0
   - Confirma que la URL base sea correcta
   - Revisa que tu cuenta tenga permisos de API

3. **Usuarios no encontrados:**
   - Verifica que los IDs de usuario existan en InvGate
   - Confirma que los usuarios tengan emails configurados

### Debugging

El servidor incluye múltiples endpoints de testing para debugging:

```bash
# Probar búsqueda de usuario
curl http://localhost:3000/test-user-lookup/123

# Probar asignación de asset
curl -X POST http://localhost:3000/test-asset-assignment \
  -H "Content-Type: application/json" \
  -d '{"asset_id": "123", "last_logged_user": "bidcom\\usuario"}'
```

## 🔒 Seguridad

- **Nunca** subas `config.py` a Git
- Usa variables de entorno en producción
- El servidor se ejecuta como usuario no-root en Docker
- Los logs no contienen información sensible

## 📝 Desarrollo

### Estructura del Proyecto

```
Webhook/
├── webhook_server.py      # Servidor principal
├── config.example.py      # Configuración de ejemplo
├── requirements.txt       # Dependencias de Python
├── Dockerfile            # Configuración de Docker
├── .gitignore           # Archivos a ignorar en Git
└── logs/                # Directorio de logs (se crea automáticamente)
```

### Agregar Nuevos Endpoints

1. Define la función en `webhook_server.py`
2. Usa el decorador `@app.route()`
3. Implementa logging apropiado
4. Agrega manejo de errores
5. Documenta el endpoint

## 🤝 Contribuciones

1. Fork el proyecto
2. Crea una rama para tu feature (`git checkout -b feature/AmazingFeature`)
3. Commit tus cambios (`git commit -m 'Add some AmazingFeature'`)
4. Push a la rama (`git push origin feature/AmazingFeature`)
5. Abre un Pull Request

## 📄 Licencia

Este proyecto está bajo la Licencia MIT. Ver el archivo `LICENSE` para más detalles.

## 🆘 Soporte

Si tienes problemas o preguntas:

1. Revisa la sección de troubleshooting
2. Verifica los logs en `logs/webhook.log`
3. Usa los endpoints de testing para debugging
4. Abre un issue en GitHub

## 🔄 Changelog

### v1.0.0
- Servidor webhook básico con integración Slack-InvGate
- Sistema de notificaciones de tickets
- Gestión automática de assets
- Endpoints de testing y debugging
- Soporte para Docker
- Sistema de logging con rotación

---

**¡Gracias por usar nuestro servidor webhook! 🎉** 