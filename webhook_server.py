"""
Servidor Webhook para Integración con Slack y Sistema de Tickets
Este servidor recibe notificaciones de tickets y las envía a usuarios de Slack.
Utiliza Flask como framework web y se integra con la API de Slack para mensajería.
"""

from flask import Flask, request, jsonify
import requests
import logging
from logging.handlers import RotatingFileHandler
import os
import subprocess
import time
import threading
import signal
import sys
import base64

# Inicialización de la aplicación Flask
app = Flask(__name__)

# Configuración del sistema de logging
# Crea un directorio 'logs' si no existe
if not os.path.exists('logs'):
    os.makedirs('logs')

# Configura un manejador de archivos rotativo para los logs
# Los archivos se rotan cuando alcanzan 10KB y se mantiene 1 backup
handler = RotatingFileHandler('logs/webhook.log', maxBytes=10000, backupCount=1)
handler.setFormatter(logging.Formatter(
    '[%(asctime)s] %(levelname)s in %(module)s: %(message)s'
))
app.logger.addHandler(handler)
app.logger.setLevel(logging.INFO)

print("Iniciando servidor Flask...")

# Token de autenticación para la API de Slack
# NOTA: En producción, este token debería estar en variables de entorno
USER_TOKEN = 'AQUI_TU_SLACK_USER_TOKEN'  # Reemplaza con tu token de Slack

# Credenciales para la API de InvGate
# NOTA: Estas son credenciales OAuth 2.0 (Client ID y Client Secret)
INVGATE_CLIENT_ID = "AQUI_TU_INVGATE_CLIENT_ID"  # Reemplaza con tu Client ID de InvGate
INVGATE_CLIENT_SECRET = "AQUI_TU_INVGATE_CLIENT_SECRET"  # Reemplaza con tu Client Secret de InvGate
INVGATE_API_BASE = "AQUI_TU_INVGATE_API_BASE_URL"  # Reemplaza con tu URL base de InvGate

# Autenticación básica con Client ID y Secret

def get_authenticated_headers():
    """
    Obtiene headers de autenticación básica con Client ID y Secret.
    
    Returns:
        dict: Headers con Authorization Basic
    """
    try:
        # Crear credenciales básicas
        credentials = base64.b64encode(f"{INVGATE_CLIENT_ID}:{INVGATE_CLIENT_SECRET}".encode()).decode()
        
        return {
            "Authorization": f"Basic {credentials}",
            "Accept": "application/vnd.api+json",
            "Content-Type": "application/vnd.api+json"
        }
    except Exception as e:
        app.logger.error(f"Error al crear headers de autenticación: {str(e)}")
        return None

def get_email_from_user_id(user_id):
    """
    Obtiene el email de un usuario consultando directamente la API de InvGate.
    
    Args:
        user_id (str|int): ID del usuario en InvGate
        
    Returns:
        str: Email del usuario si se encuentra, None si no existe
    """
    try:
        # Convertir a string para asegurar consistencia
        user_id_str = str(user_id).strip()
        
        app.logger.info(f"Consultando API de InvGate para usuario ID: {user_id_str}")
        
        # URL para obtener una persona específica
        url = f"{INVGATE_API_BASE}/people/{user_id_str}"
        
        # Preparar autenticación básica
        headers = get_authenticated_headers()
        if not headers:
            app.logger.error("No se pudo obtener headers de autenticación")
            return None
        
        # Realizar la consulta a la API
        response = requests.get(url, headers=headers, timeout=10)
        
        if response.status_code == 200:
            response_data = response.json()
            app.logger.info(f"Respuesta de API InvGate: {response_data}")
            
            # La API puede devolver un objeto o una lista
            if isinstance(response_data, list):
                app.logger.info(f"API devolvió lista con {len(response_data)} usuarios")
                # Buscar el usuario específico por ID en la lista
                user_data = None
                for user in response_data:
                    if str(user.get("id")) == user_id_str:
                        user_data = user
                        app.logger.info(f"Usuario encontrado en la lista: ID {user.get('id')}")
                        break
                
                if user_data is None:
                    app.logger.warning(f"Usuario ID {user_id_str} no encontrado en lista de {len(response_data)} usuarios")
                    return None
            else:
                user_data = response_data
            
            email = user_data.get("email")
            
            if email:
                app.logger.info(f"Usuario ID {user_id_str} encontrado: {email}")
                return email
            else:
                app.logger.warning(f"Usuario ID {user_id_str} no tiene email configurado")
                app.logger.warning(f"Datos del usuario: {user_data}")
                return None
                
        elif response.status_code == 404:
            app.logger.warning(f"Usuario ID {user_id_str} no encontrado en InvGate")
            return None
        else:
            app.logger.error(f"Error de API InvGate: {response.status_code} - {response.text}")
            return None
            
    except requests.exceptions.Timeout:
        app.logger.error(f"Timeout al consultar usuario ID {user_id}")
        return None
    except requests.exceptions.RequestException as e:
        app.logger.error(f"Error de conexión con API InvGate: {str(e)}")
        return None
    except Exception as e:
        app.logger.error(f"Error inesperado al obtener email para ID {user_id}: {str(e)}")
        return None

def get_assets_from_invgate():
    """
    Obtiene todos los assets (computadoras) desde la API de InvGate.
    
    Returns:
        list: Lista de assets si la consulta es exitosa, None si hay error
    """
    try:
        app.logger.info("Consultando API de InvGate para obtener assets")
        
        # URL para obtener assets
        url = f"{INVGATE_API_BASE}/assets-lite"
        
        # Preparar autenticación básica
        headers = get_authenticated_headers()
        if not headers:
            app.logger.error("No se pudo obtener headers de autenticación")
            return None
        
        # Realizar la consulta a la API
        response = requests.get(url, headers=headers, timeout=30)
        
        if response.status_code == 200:
            assets_data = response.json()
            app.logger.info(f"Assets obtenidos exitosamente: {len(assets_data) if isinstance(assets_data, list) else 'N/A'} assets")
            return assets_data
        else:
            app.logger.error(f"Error al obtener assets: {response.status_code} - {response.text}")
            return None
            
    except requests.exceptions.Timeout:
        app.logger.error("Timeout al consultar assets de InvGate")
        return None
    except requests.exceptions.RequestException as e:
        app.logger.error(f"Error de conexión con API InvGate para assets: {str(e)}")
        return None
    except Exception as e:
        app.logger.error(f"Error inesperado al obtener assets: {str(e)}")
        return None

def get_asset_by_id(asset_id):
    """
    Obtiene un asset específico por su ID desde la API de InvGate.
    
    Args:
        asset_id (str|int): ID del asset en InvGate
        
    Returns:
        dict: Datos del asset si se encuentra, None si no existe
    """
    try:
        asset_id_str = str(asset_id).strip()
        app.logger.info(f"Consultando API de InvGate para asset ID: {asset_id_str}")
        
        # URL para obtener un asset específico
        url = f"{INVGATE_API_BASE}/assets-lite/{asset_id_str}"
        
        # Preparar autenticación básica
        headers = get_authenticated_headers()
        if not headers:
            app.logger.error("No se pudo obtener headers de autenticación")
            return None
        
        # Realizar la consulta a la API
        response = requests.get(url, headers=headers, timeout=10)
        
        if response.status_code == 200:
            asset_data = response.json()
            app.logger.info(f"Asset ID {asset_id_str} encontrado exitosamente")
            return asset_data
        elif response.status_code == 404:
            app.logger.warning(f"Asset ID {asset_id_str} no encontrado en InvGate")
            return None
        else:
            app.logger.error(f"Error al obtener asset: {response.status_code} - {response.text}")
            return None
            
    except requests.exceptions.Timeout:
        app.logger.error(f"Timeout al consultar asset ID {asset_id}")
        return None
    except requests.exceptions.RequestException as e:
        app.logger.error(f"Error de conexión con API InvGate para asset: {str(e)}")
        return None
    except Exception as e:
        app.logger.error(f"Error inesperado al obtener asset ID {asset_id}: {str(e)}")
        return None

def extract_username_from_domain_format(domain_user):
    """
    Extrae el nombre de usuario del formato 'bidcom\\username' o 'bidcom/username'.
    
    Args:
        domain_user (str): Usuario en formato dominio\\usuario o dominio/usuario
        
    Returns:
        str: Nombre de usuario sin el dominio, None si el formato es inválido
    """
    try:
        if not domain_user or not isinstance(domain_user, str):
            app.logger.warning(f"Formato de usuario inválido: {domain_user}")
            return None
        
        # Limpiar espacios
        domain_user = domain_user.strip()
        
        # Buscar separadores comunes: \ o /
        if '\\' in domain_user:
            parts = domain_user.split('\\')
        elif '/' in domain_user:
            parts = domain_user.split('/')
        else:
            # Si no hay separador, asumir que ya es solo el username
            app.logger.info(f"No se encontró separador de dominio, usando como username: {domain_user}")
            return domain_user
        
        if len(parts) >= 2:
            # Tomar la última parte como username
            username = parts[-1].strip()
            domain = parts[0].strip()
            
            app.logger.info(f"Usuario extraído: '{username}' del formato '{domain_user}' (dominio: '{domain}')")
            return username
        else:
            app.logger.warning(f"Formato de dominio\\usuario inválido: {domain_user}")
            return None
            
    except Exception as e:
        app.logger.error(f"Error al extraer username de '{domain_user}': {str(e)}")
        return None

def find_user_by_username(username):
    """
    Busca un usuario en InvGate por su nombre de usuario (no email).
    
    Args:
        username (str): Nombre de usuario a buscar
        
    Returns:
        dict: Datos del usuario si se encuentra, None si no existe
    """
    try:
        if not username:
            return None
            
        app.logger.info(f"Buscando usuario por username: {username}")
        
        # URL para obtener todas las personas
        url = f"{INVGATE_API_BASE}/people"
        
        # Preparar autenticación básica
        headers = get_authenticated_headers()
        if not headers:
            app.logger.error("No se pudo obtener headers de autenticación")
            return None
        
        # Realizar la consulta a la API
        response = requests.get(url, headers=headers, timeout=30)
        
        if response.status_code == 200:
            users_data = response.json()
            
            if isinstance(users_data, list):
                # Buscar el usuario por username
                for user in users_data:
                    # Buscar en diferentes campos posibles para username
                    user_username = user.get("username") or user.get("user_name") or user.get("login") or user.get("account")
                    
                    if user_username and user_username.lower() == username.lower():
                        app.logger.info(f"Usuario encontrado por username '{username}': ID {user.get('id')}, Email: {user.get('email')}")
                        return user
                
                app.logger.warning(f"Usuario con username '{username}' no encontrado en {len(users_data)} usuarios")
                return None
            else:
                app.logger.error(f"Respuesta inesperada de API de usuarios: {type(users_data)}")
                return None
        else:
            app.logger.error(f"Error al obtener usuarios para buscar username: {response.status_code} - {response.text}")
            return None
            
    except requests.exceptions.Timeout:
        app.logger.error(f"Timeout al buscar usuario por username: {username}")
        return None
    except requests.exceptions.RequestException as e:
        app.logger.error(f"Error de conexión al buscar usuario por username: {str(e)}")
        return None
    except Exception as e:
        app.logger.error(f"Error inesperado al buscar usuario por username '{username}': {str(e)}")
        return None

def assign_asset_to_user(asset_id, user_id):
    """
    Asigna un asset a un usuario específico en InvGate.
    
    Args:
        asset_id (str|int): ID del asset a asignar
        user_id (str|int): ID del usuario al que asignar el asset
        
    Returns:
        bool: True si la asignación fue exitosa, False en caso contrario
    """
    try:
        asset_id_str = str(asset_id).strip()
        user_id_str = str(user_id).strip()
        
        app.logger.info(f"Asignando asset ID {asset_id_str} al usuario ID {user_id_str}")
        
        # URL para actualizar el asset
        url = f"{INVGATE_API_BASE}/assets-lite/{asset_id_str}"
        
        # Preparar autenticación básica
        headers = get_authenticated_headers()
        if not headers:
            app.logger.error("No se pudo obtener headers de autenticación")
            return False
        
        # Datos para asignar el usuario al asset (formato JSON API)
        payload = {
            "data": {
                "type": "assets-lite",
                "id": asset_id_str,
                "attributes": {
                    "person": user_id_str
                }
            }
        }
        
        # Realizar la actualización parcial
        response = requests.patch(url, headers=headers, json=payload, timeout=10)
        
        if response.status_code in [200, 201, 204]:
            app.logger.info(f"Asset ID {asset_id_str} asignado exitosamente al usuario ID {user_id_str}")
            return True
        else:
            app.logger.error(f"Error al asignar asset: {response.status_code} - {response.text}")
            return False
            
    except requests.exceptions.Timeout:
        app.logger.error(f"Timeout al asignar asset {asset_id} a usuario {user_id}")
        return False
    except requests.exceptions.RequestException as e:
        app.logger.error(f"Error de conexión al asignar asset: {str(e)}")
        return False
    except Exception as e:
        app.logger.error(f"Error inesperado al asignar asset {asset_id} a usuario {user_id}: {str(e)}")
        return False

@app.route('/test-user-lookup/<user_id>', methods=['GET'])
def test_user_lookup(user_id):
    """
    Endpoint para probar la consulta de un usuario específico en InvGate.
    Útil para debugging y verificación de la conexión API.
    
    Uso: GET /test-user-lookup/123
    """
    email = get_email_from_user_id(user_id)
    
    if email:
        return jsonify({
            "status": "success",
            "user_id": user_id,
            "email": email,
            "message": f"Usuario encontrado: {email}"
        })
    else:
        return jsonify({
            "status": "not_found",
            "user_id": user_id,
            "email": None,
            "message": f"Usuario ID {user_id} no encontrado o sin email"
        }), 404

@app.route('/api-status', methods=['GET'])
def api_status():
    """
    Endpoint para verificar el estado de la conexión con InvGate API.
    """
    try:
        # Probar conexión con un endpoint simple
        url = f"{INVGATE_API_BASE}/people"
        
        # Preparar autenticación básica
        headers = get_authenticated_headers()
        if not headers:
            return jsonify({
                "status": "error",
                "api_base": INVGATE_API_BASE,
                "error": "No se pudo obtener headers de autenticación",
                "message": "Error de autenticación básica"
            }), 500
        
        response = requests.get(url, headers=headers, timeout=5)
        
        if response.status_code == 200:
            data = response.json()
            return jsonify({
                "status": "connected",
                "api_base": INVGATE_API_BASE,
                "total_users": len(data) if isinstance(data, list) else "N/A",
                "message": "Conexión exitosa con InvGate API"
            })
        else:
            return jsonify({
                "status": "error",
                "api_base": INVGATE_API_BASE,
                "status_code": response.status_code,
                "message": f"Error de API: {response.status_code}"
            }), response.status_code
            
    except Exception as e:
        return jsonify({
            "status": "error",
            "api_base": INVGATE_API_BASE,
            "error": str(e),
            "message": "No se pudo conectar con InvGate API"
        }), 500

@app.route("/")
def home():
    """
    Endpoint principal que verifica que el servidor esté funcionando.
    Retorna un mensaje de confirmación cuando se accede a la raíz del servidor.
    """
    app.logger.info("Página principal accedida")
    return "Servidor Flask funcionando correctamente ✅"

def get_slack_user_id(email):
    """
    Obtiene el ID de usuario de Slack a partir de su dirección de correo electrónico.
    
    Args:
        email (str): Dirección de correo electrónico del usuario
        
    Returns:
        str: ID de usuario de Slack si se encuentra, None si hay error
    """
    try:
        url = "https://slack.com/api/users.lookupByEmail"
        headers = {"Authorization": f"Bearer {USER_TOKEN}"}
        params = {"email": email}
        response = requests.get(url, headers=headers, params=params)
        data = response.json()
        return data.get("user", {}).get("id")
    except Exception as e:
        app.logger.error(f"Error al obtener ID de Slack: {str(e)}")
        return None

def send_message_as_you(user_id, message):
    """
    Envía un mensaje directo a un usuario de Slack.
    
    Args:
        user_id (str): ID del usuario de Slack
        message (str): Contenido del mensaje a enviar
    """
    try:
        url = "https://slack.com/api/chat.postMessage"
        headers = {
            "Authorization": f"Bearer {USER_TOKEN}",
            "Content-Type": "application/json"
        }
        payload = {
            "channel": user_id,
            "text": message
        }
        response = requests.post(url, headers=headers, json=payload)
        app.logger.info(f"Mensaje enviado a Slack: {response.json()}")
    except Exception as e:
        app.logger.error(f"Error al enviar mensaje a Slack: {str(e)}")

@app.route('/inv-gate-webhook', methods=['POST'])
def recibir_webhook():
    """
    Endpoint principal que recibe las notificaciones de tickets.
    Procesa la información del ticket y envía una notificación al usuario correspondiente en Slack.
    
    Returns:
        tuple: (dict, int) - Respuesta JSON y código de estado HTTP
    """
    try:
        # Obtiene y registra los datos del webhook
        data = request.json
        app.logger.info(f"Webhook recibido: {data}")
        
        # Extrae la información relevante del ticket
        email = data.get("user_email")
        asunto = data.get("ticket_subject")
        ticket_id = data.get("ticket_url")
        url_ticket = f"AQUI_TU_URL_BASE_INVGATE/requests/show/index/id/{ticket_id}"

        # Busca el ID de usuario en Slack y envía la notificación
        slack_id = get_slack_user_id(email)
        if slack_id:
            mensaje = (
                "Se generó un nuevo ticket por su solicitud.\n"
                f"*Asunto:* {asunto}\n"
                f"*Número de ticket:* {ticket_id}\n"
                f"*Puedes verlo acá:* <{url_ticket}>"
            )
            send_message_as_you(slack_id, mensaje)
            return {"status": "ok"}, 200
        else:
            app.logger.warning(f"Usuario de Slack no encontrado para email: {email}")
            return {"error": "Slack user not found"}, 404
    except Exception as e:
        app.logger.error(f"Error en webhook: {str(e)}")
        return {"error": str(e)}, 500

@app.route('/approval-webhook', methods=['POST'])
def recibir_webhook_aprobacion():
    """
    Endpoint para notificaciones de aprobación de tickets.
    Procesa la información del ticket que requiere aprobación y envía una notificación 
    al aprobador correspondiente en Slack.
    
    Returns:
        tuple: (dict, int) - Respuesta JSON y código de estado HTTP
    """
    try:
        # Obtiene y registra los datos del webhook
        data = request.json
        app.logger.info(f"Webhook de aprobación recibido: {data}")
        
        # Extrae la información relevante del ticket para aprobación
        manager_id = data.get("manager_id") or data.get("Aprobador") or data.get("approver_id") or data.get("ID_Manager")  # ID del manager/aprobador
        asunto = data.get("ticket_subject")
        cliente = data.get("client_name") or data.get("user_name") or data.get("requester_name") or data.get("user_email")  # Diferentes formas de obtener el cliente
        ticket_id = data.get("ticket_url") or data.get("ticket_id")
        url_ticket = f"AQUI_TU_URL_BASE_INVGATE/requests/show/index/id/{ticket_id}"

        # Convertir ID del manager a email usando el diccionario
        if manager_id:
            email_aprobador = get_email_from_user_id(manager_id)
        else:
            email_aprobador = None

        # Validar que tenemos la información mínima necesaria
        if not email_aprobador:
            app.logger.error(f"No se pudo obtener email del aprobador. ID recibido: {manager_id}")
            return {"error": "Approver email could not be determined from ID"}, 400

        # Busca el ID del aprobador en Slack y envía la notificación
        slack_id_aprobador = get_slack_user_id(email_aprobador)
        if slack_id_aprobador:
            mensaje = (
                "Estimado/a, hay una solicitud pendiente de su aprobación.\n"
                f"*Asunto:* {asunto}\n"
                f"*Cliente:* {cliente}\n"
                f"*Número de ticket:* {ticket_id}\n"
                f"*Puedes verlo acá:* <{url_ticket}>"
            )
            send_message_as_you(slack_id_aprobador, mensaje)
            app.logger.info(f"Notificación de aprobación enviada a: {email_aprobador}")
            return {"status": "ok", "message": "Approval notification sent"}, 200
        else:
            app.logger.warning(f"Aprobador de Slack no encontrado para email: {email_aprobador}")
            return {"error": "Slack approver not found"}, 404
    except Exception as e:
        app.logger.error(f"Error en webhook de aprobación: {str(e)}")
        return {"error": str(e)}, 500

@app.route('/asset-webhook', methods=['POST'])
def recibir_webhook_asset():
    """
    Endpoint principal para procesar webhooks de assets de InvGate.
    Obtiene información del asset, extrae el último usuario logueado del formato 'bidcom\\usuario',
    busca el usuario en InvGate y asigna automáticamente el asset.
    
    Returns:
        tuple: (dict, int) - Respuesta JSON y código de estado HTTP
    """
    try:
        # Obtiene y registra los datos del webhook
        data = request.json
        app.logger.info(f"Webhook de asset recibido: {data}")
        
        # Extrae la información relevante del asset
        asset_id = data.get("asset_id") or data.get("id") or data.get("computer_id")
        asset_name = data.get("asset_name") or data.get("name") or data.get("computer_name")
        last_logged_user = data.get("last_logged_user") or data.get("last_user") or data.get("current_user")
        
        # Validar que tenemos la información mínima necesaria
        if not asset_id:
            app.logger.error("No se proporcionó asset_id en el webhook")
            return {"error": "asset_id is required"}, 400
            
        if not last_logged_user:
            app.logger.error(f"No se proporcionó last_logged_user para asset ID {asset_id}")
            return {"error": "last_logged_user is required"}, 400
        
        # Paso 1: Extraer el username del formato 'bidcom\\usuario'
        username = extract_username_from_domain_format(last_logged_user)
        if not username:
            app.logger.error(f"No se pudo extraer username de '{last_logged_user}'")
            return {"error": f"Could not extract username from '{last_logged_user}'"}, 400
        
        # Paso 2: Buscar el usuario en InvGate por username
        user_data = find_user_by_username(username)
        if not user_data:
            app.logger.warning(f"Usuario '{username}' no encontrado en InvGate")
            return {"error": f"User '{username}' not found in InvGate"}, 404
        
        user_id = user_data.get("id")
        user_email = user_data.get("email")
        
        # Paso 3: Asignar el asset al usuario (cambiar owner)
        assignment_success = assign_asset_to_user(asset_id, user_id)
        
        if assignment_success:
            app.logger.info(f"Asset ID {asset_id} asignado exitosamente al usuario '{username}' (ID: {user_id})")
            
            return {
                "status": "ok", 
                "message": "Asset owner changed successfully",
                "asset_id": asset_id,
                "new_owner": username,
                "new_owner_id": user_id,
                "extracted_from": last_logged_user
            }, 200
        else:
            app.logger.error(f"Fallo al asignar asset ID {asset_id} al usuario {username}")
            return {"error": "Failed to change asset owner"}, 500
            
    except Exception as e:
        app.logger.error(f"Error en webhook de asset: {str(e)}")
        return {"error": str(e)}, 500

@app.route('/test-asset-assignment', methods=['POST'])
def test_asset_assignment():
    """
    Endpoint de testing para probar la asignación de assets manualmente.
    
    Body JSON esperado:
    {
        "asset_id": "123",
        "last_logged_user": "bidcom\\username"
    }
    """
    try:
        data = request.json
        asset_id = data.get("asset_id")
        last_logged_user = data.get("last_logged_user")
        
        if not asset_id or not last_logged_user:
            return {"error": "asset_id and last_logged_user are required"}, 400
        
        # Simular el flujo del webhook
        app.logger.info(f"Testing asset assignment: Asset {asset_id}, User {last_logged_user}")
        
        # Extraer username
        username = extract_username_from_domain_format(last_logged_user)
        if not username:
            return {"error": f"Could not extract username from '{last_logged_user}'"}, 400
        
        # Buscar usuario
        user_data = find_user_by_username(username)
        if not user_data:
            return {"error": f"User '{username}' not found in InvGate"}, 404
        
        # Asignar asset (cambiar owner)
        assignment_success = assign_asset_to_user(asset_id, user_data.get("id"))
        
        if assignment_success:
            return {
                "status": "success",
                "message": "Test assignment completed - Owner changed",
                "extracted_username": username,
                "found_user": {
                    "id": user_data.get("id"),
                    "email": user_data.get("email"),
                    "username": user_data.get("username")
                },
                "assignment_result": "success"
            }
        else:
            return {"error": "Assignment failed"}, 500
            
    except Exception as e:
        app.logger.error(f"Error en test de asignación: {str(e)}")
        return {"error": str(e)}, 500

@app.route('/test-username-extraction/<path:domain_user>', methods=['GET'])
def test_username_extraction(domain_user):
    """
    Endpoint para probar la extracción de username desde formato de dominio.
    
    Uso: GET /test-username-extraction/bidcom\\usuario
    """
    try:
        username = extract_username_from_domain_format(domain_user)
        
        return {
            "original": domain_user,
            "extracted_username": username,
            "status": "success" if username else "failed"
        }
    except Exception as e:
        return {"error": str(e)}, 500

@app.route('/list-assets', methods=['GET'])
def list_assets():
    """
    Endpoint para listar todos los assets de InvGate.
    Útil para debugging y ver qué datos están disponibles.
    """
    try:
        assets = get_assets_from_invgate()
        
        if assets:
            # Limitar la respuesta para evitar demasiados datos
            limit = request.args.get('limit', 10, type=int)
            limited_assets = assets[:limit] if isinstance(assets, list) else assets
            
            return {
                "status": "success",
                "total_assets": len(assets) if isinstance(assets, list) else "N/A",
                "showing": len(limited_assets) if isinstance(limited_assets, list) else "N/A",
                "assets": limited_assets
            }
        else:
            return {"error": "Could not retrieve assets"}, 500
            
    except Exception as e:
        app.logger.error(f"Error al listar assets: {str(e)}")
        return {"error": str(e)}, 500

@app.route('/get-asset/<asset_id>', methods=['GET'])
def get_asset_info(asset_id):
    """
    Endpoint para obtener información detallada de un asset específico.
    
    Uso: GET /get-asset/123
    """
    try:
        asset_data = get_asset_by_id(asset_id)
        
        if asset_data:
            return {
                "status": "success",
                "asset_id": asset_id,
                "asset_data": asset_data
            }
        else:
            return {"error": f"Asset {asset_id} not found"}, 404
            
    except Exception as e:
        app.logger.error(f"Error al obtener asset {asset_id}: {str(e)}")
        return {"error": str(e)}, 500

def run_ngrok():
    """
    Función que ejecuta ngrok en un bucle continuo.
    Reinicia ngrok cada 1 hora y 45 minutos para mantener la conexión activa.
    """
    while True:
        try:
            # Inicia ngrok con la configuración especificada
            ngrok_process = subprocess.Popen(
                ['ngrok', 'http', '--url=AQUI_TU_URL_NGROK', '3000'],
                cwd=os.path.dirname(os.path.abspath(__file__))
            )
            
            # Espera 1 hora y 45 minutos (6300 segundos)
            time.sleep(6300)
            
            # Termina el proceso de ngrok y espera 5 segundos antes de reiniciar
            ngrok_process.terminate()
            time.sleep(5)
        except Exception as e:
            print(f"Error en ngrok: {e}")
            time.sleep(5)

@app.route('/webhook', methods=['POST'])
def webhook():
    """
    Endpoint de prueba para webhooks.
    Registra los datos recibidos y retorna una respuesta de éxito.
    """
    data = request.json
    print("Datos recibidos:", data)
    return jsonify({"status": "success"})

def signal_handler(signum, frame):
    """
    Manejador de señales del sistema para un apagado graceful del servidor.
    Se activa cuando se recibe SIGTERM o SIGINT.
    """
    print("Deteniendo el servicio...")
    sys.exit(0)

if __name__ == '__main__':
    # Configura los manejadores de señales para SIGTERM y SIGINT
    signal.signal(signal.SIGTERM, signal_handler)
    signal.signal(signal.SIGINT, signal_handler)
    
    # Inicia ngrok en un hilo separado
    ngrok_thread = threading.Thread(target=run_ngrok, daemon=True)
    ngrok_thread.start()
    
    # Inicia el servidor Flask
    app.run(host='0.0.0.0', port=3000)