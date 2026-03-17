#!/bin/bash

# Activar el entorno virtual
source venv/bin/activate

# Instalar dependencias si es necesario
pip install -r requirements.txt

# Iniciar el servidor Python
python3 appgpt.py 