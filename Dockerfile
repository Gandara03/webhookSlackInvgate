FROM python:3.9-slim

# Instalar dependencias del sistema necesarias
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Crear usuario no root
RUN useradd -m -u 1000 appuser

WORKDIR /app

# Copiar archivos de dependencias primero para aprovechar la caché de Docker
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar el código de la aplicación
COPY webhook_server.py .
COPY ngrok.exe .

# Crear directorio de logs y establecer permisos
RUN mkdir -p logs && chown -R appuser:appuser /app

# Cambiar al usuario no root
USER appuser

EXPOSE 5000

# Usar gunicorn como servidor WSGI
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "webhook_server:app"] 