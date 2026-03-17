#!/bin/bash

echo "🔧 Configurando entorno Python para The Pulse..."

# Verificar si Python3 está instalado
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 no está instalado. Por favor, instala Python3 primero."
    exit 1
fi

echo "✅ Python3 encontrado: $(python3 --version)"

# Crear directorio venv si no existe
if [ ! -d "venv" ]; then
    echo "📁 Creando entorno virtual..."
    python3 -m venv venv
fi

# Activar entorno virtual
echo "🔌 Activando entorno virtual..."
source venv/bin/activate

# Actualizar pip
echo "📦 Actualizando pip..."
pip install --upgrade pip

# Instalar dependencias
echo "📚 Instalando dependencias desde requirements.txt..."
if [ -f "requirements.txt" ]; then
    pip install -r requirements.txt
else
    echo "⚠️  requirements.txt no encontrado. Instalando dependencias básicas..."
    pip install flask
    pip install speechrecognition
    pip install pydub
    pip install pandas
    pip install openpyxl
    pip install xlrd
    pip install requests
fi

echo "✅ Entorno Python configurado correctamente!"
echo ""
echo "🚀 Para iniciar el servidor Python, ejecuta:"
echo "   ./start_python_server.sh"
echo ""
echo "🔍 Para verificar la instalación:"
echo "   source venv/bin/activate"
echo "   python3 -c \"import flask; print('Flask instalado correctamente')\"" 