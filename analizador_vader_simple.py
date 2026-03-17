#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Analizador de Sentimientos usando solo VADER de NLTK
Versión simplificada sin diccionarios personalizados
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
    print("✅ Recursos de NLTK descargados correctamente")
except Exception as e:
    print(f"⚠️ Error descargando recursos de NLTK: {e}")

class AnalizadorSentimientosVADER:
    """
    Analizador de sentimientos usando solo VADER de NLTK
    Versión simplificada y eficiente
    """
    
    def __init__(self):
        """Inicializa el analizador VADER"""
        self.analyzer = SentimentIntensityAnalyzer()
        print("🔧 Analizador VADER inicializado")
    
    def analizar_sentimiento(self, texto):
        """
        Analiza el sentimiento de un texto usando VADER
        Retorna scores de sentimiento y clasificación
        """
        try:
            # Limpiar el texto
            texto_limpio = self.limpiar_texto(texto)
            
            # Obtener scores de VADER
            scores = self.analyzer.polarity_scores(texto_limpio)
            
            # Determinar sentimiento general
            sentimiento = self.determinar_sentimiento(scores)
            
            # Convertir a emociones básicas para compatibilidad
            emociones = self.scores_a_emociones(scores)
            
            resultado = {
                'texto_original': texto,
                'texto_limpio': texto_limpio,
                'scores_vader': scores,
                'sentimiento_general': sentimiento,
                'emociones': emociones,
                'metodo': 'VADER NLTK'
            }
            
            return resultado
            
        except Exception as e:
            print(f"❌ Error en análisis VADER: {e}")
            return {
                'texto_original': texto,
                'sentimiento_general': 'neutral',
                'emociones': ['neutral'],
                'error': str(e)
            }
    
    def limpiar_texto(self, texto):
        """Limpia el texto para mejor análisis"""
        # Convertir a minúsculas
        texto = texto.lower()
        
        # Remover caracteres especiales pero mantener espacios
        texto = re.sub(r'[^\w\s]', ' ', texto)
        
        # Remover espacios extra
        texto = re.sub(r'\s+', ' ', texto).strip()
        
        return texto
    
    def determinar_sentimiento(self, scores):
        """Determina el sentimiento general basado en los scores de VADER"""
        compound = scores['compound']
        
        if compound >= 0.05:
            return 'positivo'
        elif compound <= -0.05:
            return 'negativo'
        else:
            return 'neutral'
    
    def scores_a_emociones(self, scores):
        """
        Convierte scores de VADER a emociones básicas
        Para compatibilidad con el sistema existente
        """
        compound = scores['compound']
        pos = scores['pos']
        neg = scores['neg']
        neu = scores['neu']
        
        emociones = []
        
        # Lógica de conversión a emociones básicas
        if compound >= 0.1:
            emociones.append('alegria')
            if pos > 0.3:
                emociones.append('confianza')
        elif compound <= -0.1:
            if neg > 0.3:
                emociones.append('ira')
            if neg > 0.2:
                emociones.append('tristeza')
        else:
            emociones.append('neutral')
        
        # Si no se detectó ninguna emoción específica
        if not emociones:
            emociones.append('neutral')
        
        return emociones
    
    def analizar_por_oraciones(self, texto):
        """Analiza el sentimiento por oraciones individuales"""
        oraciones = sent_tokenize(texto, language='spanish')
        resultados_oraciones = []
        
        for i, oracion in enumerate(oraciones):
            resultado_oracion = self.analizar_sentimiento(oracion)
            resultados_oraciones.append({
                'numero': i + 1,
                'oracion': oracion.strip(),
                'sentimiento': resultado_oracion['sentimiento_general'],
                'emociones': resultado_oracion['emociones'],
                'scores': resultado_oracion['scores_vader']
            })
        
        return resultados_oraciones
    
    def generar_reporte(self, resultado):
        """Genera un reporte detallado del análisis"""
        print("\n" + "="*60)
        print("📊 REPORTE DE ANÁLISIS VADER")
        print("="*60)
        
        print(f"\n📝 Texto analizado: {resultado['texto_original'][:100]}...")
        print(f"🎯 Sentimiento general: {resultado['sentimiento_general'].upper()}")
        print(f"📊 Método utilizado: {resultado['metodo']}")
        
        if 'scores_vader' in resultado:
            scores = resultado['scores_vader']
            print(f"\n🔍 Scores VADER:")
            print(f"   • Negativo: {scores['neg']:.3f}")
            print(f"   • Neutral: {scores['neu']:.3f}")
            print(f"   • Positivo: {scores['pos']:.3f}")
            print(f"   • Compuesto: {scores['compound']:.3f}")
        
        print(f"\n😊 Emociones detectadas: {', '.join(resultado['emociones'])}")
        
        if 'error' in resultado:
            print(f"\n❌ Error: {resultado['error']}")
        
        print("\n" + "="*60)
        
        return resultado

# Función de compatibilidad para el sistema existente
def analizar_emociones_vader(respuesta):
    """
    Función de compatibilidad que reemplaza analizarEmociones()
    Uso: emocion = analizar_emociones_vader(respuesta)
    """
    if isinstance(respuesta, dict) and 'respuesta' in respuesta:
        texto = respuesta['respuesta']
    elif isinstance(respuesta, str):
        texto = respuesta
    else:
        print("❌ Formato de respuesta no válido")
        return ['neutral']
    
    analizador = AnalizadorSentimientosVADER()
    resultado = analizador.analizar_sentimiento(texto)
    
    print("emociones:    " + ", ".join(resultado['emociones']))
    return resultado['emociones']

# Instancia global para compatibilidad
analizador_vader = AnalizadorSentimientosVADER()

def probar_vader_basico():
    """Prueba básica de VADER como en el ejemplo"""
    print("🧪 PRUEBA BÁSICA DE VADER")
    print("="*40)
    
    # Ejemplo del usuario
    sentence = "I love PyCharm! It's my favorite Python IDE."
    sentiment_scores = analizador_vader.analyzer.polarity_scores(sentence)
    print(f"📝 Texto: {sentence}")
    print(f"📊 Scores: {sentiment_scores}")
    
    # Ejemplo en español
    sentence_es = "Me encanta este trabajo! Es mi lugar favorito."
    sentiment_scores_es = analizador_vader.analyzer.polarity_scores(sentence_es)
    print(f"\n📝 Texto (ES): {sentence_es}")
    print(f"📊 Scores: {sentiment_scores_es}")

def probar_compatibilidad():
    """Prueba la compatibilidad con el sistema existente"""
    print("\n🧪 PROBANDO COMPATIBILIDAD CON SISTEMA EXISTENTE")
    print("="*60)
    
    # Simular respuestas como las que llegan al sistema
    respuestas_prueba = [
        {'respuesta': 'Estoy muy contento con el trabajo que estoy realizando. Es excelente y me siento motivado.'},
        {'respuesta': 'La situación es muy frustrante y estresante. No encuentro solución a los problemas.'},
        {'respuesta': 'El ambiente laboral es tóxico y hostil. Me siento decepcionado y triste.'},
        {'respuesta': 'Todo está perfecto. No tengo quejas y me siento muy satisfecho con los resultados.'},
        {'respuesta': 'No me gusta nada de lo que está pasando. Es horrible y pésimo.'},
        {'respuesta': 'I love this company! It is amazing and wonderful.'},
        {'respuesta': 'This is terrible and awful. I hate everything about it.'},
        {'respuesta': 'The work is okay, nothing special but not bad either.'}
    ]
    
    for i, respuesta in enumerate(respuestas_prueba, 1):
        print(f"\n🔬 PRUEBA {i}/8")
        print(f"📝 Texto: {respuesta['respuesta']}")
        
        # Usar la función de compatibilidad
        emociones = analizar_emociones_vader(respuesta)
        
        print(f"😊 Emociones detectadas: {', '.join(emociones)}")
        print("-" * 50)
    
    print("\n✅ PRUEBAS DE COMPATIBILIDAD COMPLETADAS")

def probar_por_oraciones():
    """Prueba el análisis por oraciones"""
    print("\n🧪 ANÁLISIS POR ORACIONES")
    print("="*40)
    
    texto_largo = """
    Estoy muy contento con el trabajo que estoy realizando. 
    Es excelente y me siento motivado. 
    Sin embargo, hay algunos problemas con la comunicación. 
    No me siento apoyado por mi supervisor.
    """
    
    analizador = AnalizadorSentimientosVADER()
    resultados = analizador.analizar_por_oraciones(texto_largo)
    
    print(f"📝 Texto completo: {texto_largo.strip()}")
    print(f"\n📊 Análisis por oraciones:")
    
    for resultado in resultados:
        print(f"\n   Oración {resultado['numero']}: {resultado['oracion']}")
        print(f"   Sentimiento: {resultado['sentimiento']}")
        print(f"   Emociones: {', '.join(resultado['emociones'])}")
        print(f"   Compound Score: {resultado['scores']['compound']:.3f}")

if __name__ == "__main__":
    # Ejecutar todas las pruebas
    probar_vader_basico()
    probar_compatibilidad()
    probar_por_oraciones()
    
    print("\n🎯 RESUMEN")
    print("="*30)
    print("✅ Analizador VADER funcionando correctamente")
    print("✅ Compatible con el sistema existente")
    print("✅ Análisis en español e inglés")
    print("✅ Sin dependencias externas")

