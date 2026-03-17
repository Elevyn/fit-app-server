#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Analizador de Sentimientos VADER - Reemplazo directo para DeepSeek
Versión final optimizada para español
"""

import nltk
from nltk.sentiment.vader import SentimentIntensityAnalyzer
import re

# Descargar recursos necesarios de NLTK
try:
    nltk.download('vader_lexicon', quiet=True)
    nltk.download('punkt', quiet=True)
    nltk.download('punkt_tab', quiet=True)
except:
    pass

# Inicializar analizador VADER
analyzer = SentimentIntensityAnalyzer()

def analizarEmociones(respuesta):
    """
    Función principal que reemplaza el analizador de DeepSeek
    Compatible con el código existente de appgpt.py
    """
    try:
        # Extraer texto de la respuesta
        if isinstance(respuesta, dict) and 'respuesta' in respuesta:
            texto = respuesta['respuesta']
        elif isinstance(respuesta, str):
            texto = respuesta
        else:
            print("❌ Formato de respuesta no válido")
            return ['neutral']
        
        # Limpiar texto
        texto_limpio = limpiar_texto(texto)
        
        # Obtener scores de VADER
        scores = analyzer.polarity_scores(texto_limpio)
        
        # Convertir scores a emociones
        emociones = scores_a_emociones(scores, texto_limpio)
        
        # Imprimir resultado (compatible con código existente)
        print("emociones:    " + ", ".join(emociones))
        
        return emociones
        
    except Exception as e:
        print(f"❌ Error en análisis: {e}")
        return ['neutral']

def limpiar_texto(texto):
    """Limpia el texto para mejor análisis"""
    # Convertir a minúsculas
    texto = texto.lower()
    
    # Remover caracteres especiales pero mantener espacios
    texto = re.sub(r'[^\w\s]', ' ', texto)
    
    # Remover espacios extra
    texto = re.sub(r'\s+', ' ', texto).strip()
    
    return texto

def scores_a_emociones(scores, texto):
    """
    Convierte scores de VADER a emociones básicas
    Optimizado para español con palabras clave
    """
    compound = scores['compound']
    pos = scores['pos']
    neg = scores['neg']
    
    emociones = []
    
    # Palabras clave en español para mejorar detección
    palabras_positivas = [
        'excelente', 'bueno', 'genial', 'maravilloso', 'satisfecho', 'contento', 
        'feliz', 'motivado', 'perfecto', 'ideal', 'fantástico', 'increíble',
        'amazing', 'wonderful', 'great', 'love', 'like', 'good', 'best'
    ]
    
    palabras_negativas = [
        'terrible', 'horrible', 'pésimo', 'malo', 'frustrante', 'estresante', 
        'tóxico', 'hostil', 'decepcionante', 'insatisfecho', 'awful', 'hate', 
        'bad', 'terrible', 'worst', 'hate', 'dislike'
    ]
    
    palabras_ira = [
        'ira', 'furioso', 'enojado', 'angry', 'furious', 'frustrante', 
        'estresante', 'tóxico', 'hostil', 'molesto'
    ]
    
    palabras_tristeza = [
        'triste', 'decepcionado', 'sad', 'disappointed', 'melancólico',
        'deprimido', 'desanimado', 'abatido'
    ]
    
    # Detectar palabras clave en el texto
    texto_lower = texto.lower()
    tiene_positivas = any(palabra in texto_lower for palabra in palabras_positivas)
    tiene_negativas = any(palabra in texto_lower for palabra in palabras_negativas)
    tiene_ira = any(palabra in texto_lower for palabra in palabras_ira)
    tiene_tristeza = any(palabra in texto_lower for palabra in palabras_tristeza)
    
    # Lógica de conversión mejorada
    if compound >= 0.1 or (pos > 0.2 and tiene_positivas):
        emociones.append('alegria')
        if pos > 0.3:
            emociones.append('confianza')
    elif compound <= -0.1 or (neg > 0.2 and tiene_negativas):
        if neg > 0.3 or tiene_ira:
            emociones.append('ira')
        if neg > 0.2 or tiene_tristeza:
            emociones.append('tristeza')
    else:
        # Análisis adicional para casos neutros
        if tiene_positivas and not tiene_negativas:
            emociones.append('alegria')
        elif tiene_negativas and not tiene_positivas:
            if tiene_ira:
                emociones.append('ira')
            elif tiene_tristeza:
                emociones.append('tristeza')
            else:
                emociones.append('tristeza')
        else:
            emociones.append('neutral')
    
    # Si no se detectó ninguna emoción específica
    if not emociones:
        emociones.append('neutral')
    
    return emociones

# Función de compatibilidad para cargar historial (no hace nada pero mantiene compatibilidad)
def cargar_historial():
    """Función de compatibilidad - no hace nada en VADER"""
    pass

# Ejemplo de uso
if __name__ == "__main__":
    print("🧪 PROBANDO ANALIZADOR VADER FINAL")
    print("="*50)
    
    # Textos de prueba
    textos_prueba = [
        "Estoy muy contento con el trabajo que estoy realizando. Es excelente y me siento motivado.",
        "La situación es muy frustrante y estresante. No encuentro solución a los problemas.",
        "El ambiente laboral es tóxico y hostil. Me siento decepcionado y triste.",
        "Todo está perfecto. No tengo quejas y me siento muy satisfecho con los resultados.",
        "No me gusta nada de lo que está pasando. Es horrible y pésimo.",
        "I love this company! It is amazing and wonderful.",
        "This is terrible and awful. I hate everything about it."
    ]
    
    for i, texto in enumerate(textos_prueba, 1):
        print(f"\n🔬 PRUEBA {i}/7")
        print(f"📝 Texto: {texto}")
        
        # Simular formato de respuesta del sistema
        respuesta = {'respuesta': texto}
        
        # Usar la función principal
        emociones = analizarEmociones(respuesta)
        
        print(f"😊 Emociones detectadas: {', '.join(emociones)}")
        print("-" * 50)
    
    print("\n✅ PRUEBAS COMPLETADAS")
    print("\n🎯 INSTRUCCIONES PARA INTEGRAR EN appgpt.py:")
    print("="*60)
    print("1. Copiar este archivo como 'analizador_vader.py' en el directorio server/")
    print("2. En appgpt.py, cambiar la línea 5:")
    print("   ANTES: from analizarEmociones import AnalizadorEmociones")
    print("   DESPUÉS: from analizador_vader import analizarEmociones")
    print("3. Eliminar las líneas 52-55 (inicialización del analizador)")
    print("4. Eliminar la línea 71 (inicialización de OpenAI)")
    print("5. ¡Listo! El sistema funcionará sin DeepSeek")

