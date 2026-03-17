#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Analizador de Sentimientos VADER + DeepSeek para Traducción
Usa DeepSeek solo para traducir al inglés y VADER para análisis preciso
"""

import os
import nltk
from nltk.sentiment.vader import SentimentIntensityAnalyzer
from openai import OpenAI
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

# Inicializar cliente DeepSeek para traducción
client = OpenAI(
    api_key=os.environ.get("DEEPSEEK_API_KEY", ""),
    base_url="https://api.deepseek.com"
)

def traducir_a_ingles(texto):
    """
    Traduce el texto al inglés usando DeepSeek
    Solo se usa DeepSeek para traducción, no para análisis
    """
    try:
        # Verificar si el texto ya está en inglés
        palabras_ingles = ['the', 'is', 'are', 'was', 'were', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may', 'might', 'must', 'can', 'this', 'that', 'these', 'those', 'i', 'you', 'he', 'she', 'it', 'we', 'they', 'am', 'be', 'been', 'being']
        texto_lower = texto.lower()
        
        # Si contiene muchas palabras en inglés, probablemente ya está en inglés
        if sum(1 for palabra in palabras_ingles if f' {palabra} ' in f' {texto_lower} ') >= 3:
            print(f"🌐 Texto ya está en inglés, no se requiere traducción")
            return texto
        
        # Traducir usando DeepSeek
        print(f"🌐 Traduciendo texto al inglés...")
        
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=[
                {
                    "role": "system",
                    "content": "You are a professional translator. Translate the following text to English preserving the emotional tone and sentiment. Use natural, emotionally accurate English expressions. Return ONLY the translation, nothing else."
                },
                {
                    "role": "user",
                    "content": texto
                }
            ],
            temperature=0.3,
            max_tokens=500
        )
        
        traduccion = response.choices[0].message.content.strip()
        print(f"✅ Traducción completada: {traduccion[:80]}...")
        
        return traduccion
        
    except Exception as e:
        print(f"⚠️ Error en traducción, usando texto original: {e}")
        return texto

def analizarEmociones(respuesta):
    """
    Función principal que analiza emociones:
    1. Traduce al inglés con DeepSeek
    2. Analiza sentimiento con VADER
    3. Convierte a emociones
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
        
        print(f"📝 Texto original: {texto[:100]}...")
        
        # Traducir al inglés para mejor análisis
        texto_ingles = traducir_a_ingles(texto)
        
        # Limpiar texto traducido
        texto_limpio = limpiar_texto(texto_ingles)
        
        # Obtener scores de VADER (funciona mejor en inglés)
        scores = analyzer.polarity_scores(texto_limpio)
        
        print(f"📊 VADER Scores: compound={scores['compound']:.3f}, pos={scores['pos']:.3f}, neg={scores['neg']:.3f}, neu={scores['neu']:.3f}")
        
        # Convertir scores a emociones
        emociones = scores_a_emociones(scores, texto_limpio, texto)
        
        # Imprimir resultado (compatible con código existente)
        print("emociones:    " + ", ".join(emociones))
        
        return emociones
        
    except Exception as e:
        print(f"❌ Error en análisis: {e}")
        import traceback
        traceback.print_exc()
        return ['neutral']

def analizarEmocionesConOraciones(respuesta):
    """
    Función extendida que analiza emociones por oraciones
    Retorna: {
        'emociones': ['alegria', 'tristeza'],
        'oraciones_por_emocion': {
            'alegria': ['oración 1', 'oración 2'],
            'tristeza': ['oración 3']
        },
        'scores_por_oracion': [...],
        'texto_original': 'texto completo'
    }
    """
    try:
        from nltk.tokenize import sent_tokenize
        
        # Extraer texto de la respuesta
        if isinstance(respuesta, dict) and 'respuesta' in respuesta:
            texto = respuesta['respuesta']
        elif isinstance(respuesta, str):
            texto = respuesta
        else:
            print("❌ Formato de respuesta no válido")
            return {
                'emociones': ['neutral'],
                'oraciones_por_emocion': {'neutral': [texto]},
                'texto_original': texto
            }
        
        print(f"📝 Analizando texto por oraciones: {texto[:100]}...")
        
        # Dividir en oraciones (en español primero)
        oraciones_originales = sent_tokenize(texto, language='spanish')
        
        # Diccionario para almacenar oraciones por emoción
        oraciones_por_emocion = {
            'alegria': [],
            'tristeza': [],
            'ira': [],
            'miedo': [],
            'confianza': [],
            'sorpresa': [],
            'disgusto': [],
            'neutral': []
        }
        
        # Analizar cada oración
        todas_emociones = set()
        scores_por_oracion = []
        
        for i, oracion_original in enumerate(oraciones_originales):
            if len(oracion_original.strip()) < 5:
                continue
            
            print(f"\n  Analizando oración {i+1}/{len(oraciones_originales)}: {oracion_original[:60]}...")
            
            # Traducir la oración
            oracion_ingles = traducir_a_ingles(oracion_original)
            oracion_limpia = limpiar_texto(oracion_ingles)
            
            # Obtener scores de VADER
            scores = analyzer.polarity_scores(oracion_limpia)
            
            # Convertir scores a emociones para esta oración
            emociones_oracion = scores_a_emociones(scores, oracion_limpia, oracion_original)
            
            # Almacenar información
            scores_por_oracion.append({
                'oracion_original': oracion_original,
                'oracion_ingles': oracion_ingles,
                'scores': scores,
                'emociones': emociones_oracion
            })
            
            # Agregar la oración a cada emoción detectada
            for emocion in emociones_oracion:
                if emocion in oraciones_por_emocion:
                    oraciones_por_emocion[emocion].append(oracion_original)
                    todas_emociones.add(emocion)
        
        # Convertir set a lista ordenada
        emociones_finales = sorted(list(todas_emociones))
        
        if not emociones_finales:
            emociones_finales = ['neutral']
            oraciones_por_emocion['neutral'] = [texto]
        
        # Limpiar emociones vacías del resultado
        oraciones_por_emocion = {k: v for k, v in oraciones_por_emocion.items() if v}
        
        resultado = {
            'emociones': emociones_finales,
            'oraciones_por_emocion': oraciones_por_emocion,
            'scores_por_oracion': scores_por_oracion,
            'texto_original': texto,
            'total_oraciones': len(oraciones_originales)
        }
        
        print(f"\n✅ Análisis completo:")
        print(f"   Emociones detectadas: {', '.join(emociones_finales)}")
        for emocion, oraciones in oraciones_por_emocion.items():
            print(f"   {emocion.capitalize()}: {len(oraciones)} oración(es)")
        
        return resultado
        
    except Exception as e:
        print(f"❌ Error en análisis por oraciones: {e}")
        import traceback
        traceback.print_exc()
        return {
            'emociones': ['neutral'],
            'oraciones_por_emocion': {'neutral': [texto]},
            'texto_original': texto
        }

def limpiar_texto(texto):
    """Limpia el texto para mejor análisis"""
    # Convertir a minúsculas
    texto = texto.lower()
    
    # Remover caracteres especiales pero mantener espacios y apóstrofes
    texto = re.sub(r'[^\w\s\']', ' ', texto)
    
    # Remover espacios extra
    texto = re.sub(r'\s+', ' ', texto).strip()
    
    return texto

def scores_a_emociones(scores, texto_ingles, texto_original):
    """
    Convierte scores de VADER a emociones básicas
    Análisis más fino usando el texto en inglés
    """
    compound = scores['compound']
    pos = scores['pos']
    neg = scores['neg']
    neu = scores['neu']
    
    emociones = []
    
    # Palabras clave en inglés para detección precisa
    palabras_alegria = ['happy', 'joy', 'excited', 'pleased', 'satisfied', 'content', 'delighted', 'wonderful', 'excellent', 'great', 'amazing', 'fantastic', 'love', 'enjoy', 'good', 'best', 'motivated', 'inspired', 'proud']
    
    palabras_tristeza = ['sad', 'unhappy', 'disappointed', 'depressed', 'upset', 'down', 'miserable', 'gloomy', 'sorry', 'regret', 'unfortunate', 'bad', 'terrible', 'awful', 'poor', 'worst', 'loss', 'lost']
    
    palabras_ira = ['angry', 'mad', 'furious', 'irritated', 'annoyed', 'frustrated', 'hostile', 'rage', 'hate', 'resent', 'bitter', 'toxic', 'stressful', 'unfair', 'unjust', 'conflict']
    
    palabras_miedo = ['afraid', 'scared', 'fear', 'worried', 'anxious', 'nervous', 'uncertain', 'concerned', 'stress', 'pressure', 'tension', 'panic', 'terror']
    
    palabras_confianza = ['trust', 'confident', 'sure', 'certain', 'reliable', 'stable', 'secure', 'believe', 'faith', 'recommend', 'support']
    
    palabras_sorpresa = ['surprised', 'amazed', 'astonished', 'shocked', 'unexpected', 'sudden', 'incredible', 'unbelievable']
    
    palabras_disgusto = ['disgusted', 'revolted', 'repulsed', 'offensive', 'repugnant', 'nasty', 'gross']
    
    # Detectar palabras clave en el texto en inglés
    texto_lower = texto_ingles.lower()
    
    tiene_alegria = any(palabra in texto_lower for palabra in palabras_alegria)
    tiene_tristeza = any(palabra in texto_lower for palabra in palabras_tristeza)
    tiene_ira = any(palabra in texto_lower for palabra in palabras_ira)
    tiene_miedo = any(palabra in texto_lower for palabra in palabras_miedo)
    tiene_confianza = any(palabra in texto_lower for palabra in palabras_confianza)
    tiene_sorpresa = any(palabra in texto_lower for palabra in palabras_sorpresa)
    tiene_disgusto = any(palabra in texto_lower for palabra in palabras_disgusto)
    
    # Análisis contextual adicional
    palabras_positivas_fuertes = ['love', 'amazing', 'wonderful', 'excellent', 'fantastic', 'incredible', 'great', 'best']
    palabras_negativas_fuertes = ['hate', 'terrible', 'awful', 'horrible', 'worst', 'disgusting']
    
    tiene_positivas_fuertes = any(palabra in texto_lower for palabra in palabras_positivas_fuertes)
    tiene_negativas_fuertes = any(palabra in texto_lower for palabra in palabras_negativas_fuertes)
    
    # Lógica de conversión basada en compound score y palabras clave
    
    # Sentimiento muy positivo
    if compound >= 0.5 or (compound >= 0.3 and tiene_positivas_fuertes):
        emociones.append('alegria')
        if tiene_confianza:
            emociones.append('confianza')
        if tiene_sorpresa:
            emociones.append('sorpresa')
    
    # Sentimiento positivo
    elif compound >= 0.05:
        if tiene_alegria or tiene_positivas_fuertes:
            emociones.append('alegria')
        if tiene_confianza:
            emociones.append('confianza')
        if tiene_sorpresa:
            emociones.append('sorpresa')
        if not emociones:
            emociones.append('alegria')
    
    # Sentimiento muy negativo
    elif compound <= -0.5 or (compound <= -0.3 and tiene_negativas_fuertes):
        if tiene_ira:
            emociones.append('ira')
        if tiene_tristeza:
            emociones.append('tristeza')
        if tiene_miedo:
            emociones.append('miedo')
        if tiene_disgusto:
            emociones.append('disgusto')
        if not emociones:
            emociones.extend(['ira', 'tristeza'])
    
    # Sentimiento negativo
    elif compound <= -0.05:
        if tiene_ira:
            emociones.append('ira')
        if tiene_tristeza:
            emociones.append('tristeza')
        if tiene_miedo:
            emociones.append('miedo')
        if tiene_disgusto:
            emociones.append('disgusto')
        if not emociones:
            emociones.append('tristeza')
    
    # Sentimiento neutral
    else:
        # Analizar palabras clave específicas
        if tiene_alegria and not tiene_tristeza:
            emociones.append('alegria')
        elif tiene_tristeza and not tiene_alegria:
            emociones.append('tristeza')
        elif tiene_ira:
            emociones.append('ira')
        elif tiene_miedo:
            emociones.append('miedo')
        elif tiene_sorpresa:
            emociones.append('sorpresa')
        elif tiene_positivas_fuertes:
            emociones.append('alegria')
        elif tiene_negativas_fuertes:
            emociones.append('tristeza')
        else:
            emociones.append('neutral')
    
    # Si no se detectó ninguna emoción específica
    if not emociones:
        emociones.append('neutral')
    
    return emociones

def cargar_historial():
    """Función de compatibilidad - no hace nada en VADER"""
    pass

# Ejemplo de uso y pruebas
if __name__ == "__main__":
    print("🧪 PROBANDO ANALIZADOR VADER + DEEPSEEK (TRADUCCIÓN)")
    print("="*60)
    
    # Textos de prueba en español
    textos_prueba = [
        "Estoy muy contento con el trabajo que estoy realizando. Es excelente y me siento motivado.",
        "La situación es muy frustrante y estresante. No encuentro solución a los problemas.",
        "El ambiente laboral es tóxico y hostil. Me siento decepcionado y triste.",
        "Todo está perfecto. No tengo quejas y me siento muy satisfecho con los resultados.",
        "No me gusta nada de lo que está pasando. Es horrible y pésimo.",
        "Me siento ansioso y preocupado por el futuro de la empresa.",
        "¡Esto es increíble! No puedo creer lo bien que salió todo.",
        "Tengo mucho miedo de perder mi trabajo. La incertidumbre me tiene muy estresado.",
        "I love this company! It is amazing and wonderful.",
        "This is terrible and awful. I hate everything about it."
    ]
    
    for i, texto in enumerate(textos_prueba, 1):
        print(f"\n{'='*60}")
        print(f"🔬 PRUEBA {i}/10")
        print(f"{'='*60}")
        
        # Simular formato de respuesta del sistema
        respuesta = {'respuesta': texto}
        
        # Usar la función principal
        emociones = analizarEmociones(respuesta)
        
        print(f"😊 Emociones finales: {', '.join(emociones)}")
        print("-" * 60)
    
    print("\n✅ PRUEBAS COMPLETADAS")
    print("\n🎯 INSTRUCCIONES PARA INTEGRAR EN appgpt.py:")
    print("="*60)
    print("1. En appgpt.py, cambiar la línea 5:")
    print("   ANTES: from analizarEmociones import AnalizadorEmociones")
    print("   DESPUÉS: from analizador_vader_deepseek import analizarEmociones")
    print("2. Eliminar las líneas 52-55 (inicialización del analizador)")
    print("3. Eliminar la línea 71 (inicialización de OpenAI)")
    print("4. La función analizarEmociones ya NO es necesaria, se importa directamente")
    print("\n💡 VENTAJAS:")
    print("✅ Traducción precisa con DeepSeek")
    print("✅ Análisis fino con VADER en inglés")
    print("✅ Mejor detección de emociones")
    print("✅ Compatible con código existente")
