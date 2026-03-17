#!/bin/bash

echo "🔄 Reiniciando servidor Python..."

# Detener procesos de Python en puerto 5005
echo "⏹️  Deteniendo procesos existentes..."
lsof -ti:5005 | xargs kill -9 2>/dev/null || true

# Esperar un momento
sleep 2

# Activar entorno virtual
echo "🔌 Activando entorno virtual..."
source venv/bin/activate

# Iniciar servidor Python
echo "🚀 Iniciando servidor Python optimizado..."
python3 appgpt.py 