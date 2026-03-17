#!/bin/bash

echo "Deteniendo servidor Node.js..."
pkill -f "node.*index.js" || true

echo "Esperando 2 segundos..."
sleep 2

echo "Iniciando servidor Node.js..."
node index.js 