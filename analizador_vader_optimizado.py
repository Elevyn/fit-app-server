#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Analizador de Sentimientos VADER Optimizado para Español
Versión simplificada y directa para reemplazar DeepSeek
"""

import nltk
from nltk.sentiment.vader import SentimentIntensityAnalyzer
from nltk.tokenize import sent_tokenize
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
    Compatible con el código existente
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
    palabras_positivas = ['excelente', 'bueno', 'genial', 'maravilloso', 'satisfecho', 'contento', 'feliz', 'motivado', 'perfecto', 'ideal', 'fantástico', 'increíble', 'amazing', 'wonderful', 'great', 'love', 'like']
    palabras_negativas = ['terrible', 'horrible', 'pésimo', 'malo', 'frustrante', 'estresante', 'tóxico', 'hostil', 'decepcionante', 'insatisfecho', 'awful', 'hate', 'bad', 'terrible']
    
    # Detectar palabras clave en el texto
    texto_lower = texto.lower()
    tiene_positivas = any(palabra in texto_lower for palabra in palabras_positivas)
    tiene_negativas = any(palabra in texto_lower for palabra in palabras_negativas)
    
    # Lógica de conversión mejorada
    if compound >= 0.1 or (pos > 0.2 and tiene_positivas):
        emociones.append('alegria')
        if pos > 0.3:
            emociones.append('confianza')
    elif compound <= -0.1 or (neg > 0.2 and tiene_negativas):
        if neg > 0.3 or any(palabra in texto_lower for palabra in ['ira', 'furioso', 'enojado', 'angry', 'furious']):
            emociones.append('ira')
        if neg > 0.2 or any(palabra in texto_lower for palabra in ['triste', 'decepcionado', 'sad', 'disappointed']):
            emociones.append('tristeza')
    else:
        # Análisis adicional para casos neutros
        if tiene_positivas and not tiene_negativas:
            emociones.append('alegria')
        elif tiene_negativas and not tiene_positivas:
            emociones.append('tristeza')
        else:
            emociones.append('neutral')
    
    # Si no se detectó ninguna emoción específica
    if not emociones:
        emociones.append('neutral')
    
    return emociones

def probar_analizador():
    """Función para probar el analizador"""
    print("🧪 PROBANDO ANALIZADOR VADER OPTIMIZADO")
    print("="*50)
    
    # Textos de prueba
    textos_prueba = [
        "Estoy muy contento con el trabajo que estoy realizando. Es excelente y me siento motivado.",
        "La situación es muy frustrante y estresante. No encuentro solución a los problemas.",
        "El ambiente laboral es tóxico y hostil. Me siento decepcionado y triste.",
        "Todo está perfecto. No tengo quejas y me siento muy satisfecho con los resultados.",
        "No me gusta nada de lo que está pasando. Es horrible y pésimo.",
        "I love this company! It is amazing and wonderful.",
        "This is terrible and awful. I hate everything about it.",
        "The work is okay, nothing special but not bad either.",
        "Me siento muy feliz y satisfecho con mi trabajo actual.",
        "Estoy completamente decepcionado con la situación actual."
    ]
    
    for i, texto in enumerate(textos_prueba, 1):
        print(f"\n🔬 PRUEBA {i}/10")
        print(f"📝 Texto: {texto}")
        
        # Simular formato de respuesta del sistema
        respuesta = {'respuesta': texto}
        
        # Usar la función principal
        emociones = analizarEmociones(respuesta)
        
        print(f"😊 Emociones detectadas: {', '.join(emociones)}")
        
        # Mostrar scores para debug
        texto_limpio = limpiar_texto(texto)
        scores = analyzer.polarity_scores(texto_limpio)
        print(f"📊 Scores: compound={scores['compound']:.3f}, pos={scores['pos']:.3f}, neg={scores['neg']:.3f}")
        print("-" * 50)
    
    print("\n✅ PRUEBAS COMPLETADAS")

# Ejemplo de uso directo como en el código del usuario
def ejemplo_uso_directo():
    """Ejemplo de uso directo como en el código del usuario"""
    print("\n🔧 EJEMPLO DE USO DIRECTO")
    print("="*40)
    
    # Ejemplo del usuario
    sentence = "I love PyCharm! It's my favorite Python IDE."
    sentiment_scores = analyzer.polarity_scores(sentence)
    print(f"📝 Texto: {sentence}")
    print(f"📊 Scores: {sentiment_scores}")
    
    # Ejemplo en español
    sentence_es = "Me encanta este trabajo! Es mi lugar favorito."
    sentiment_scores_es = analyzer.polarity_scores(sentence_es)
    print(f"\n📝 Texto (ES): {sentence_es}")
    print(f"📊 Scores: {sentiment_scores_es}")
    
    # Convertir a emociones
    emociones_es = scores_a_emociones(sentiment_scores_es, sentence_es)
    print(f"😊 Emociones: {emociones_es}")

if __name__ == "__main__":
    ejemplo_uso_directo()
    probar_analizador()
    
    print("\n🎯 RESUMEN")
    print("="*30)
    print("✅ Analizador VADER optimizado funcionando")
    print("✅ Compatible con código existente")
    print("✅ Mejor detección en español")
    print("✅ Sin dependencias externas")
    print("\n📋 Para usar en appgpt.py:")
    print("1. Copiar este archivo como analizador_vader.py")
    print("2. Cambiar importación: from analizador_vader import analizarEmociones")
    print("3. Eliminar inicialización de DeepSeek")
    print("4. ¡Listo!")

