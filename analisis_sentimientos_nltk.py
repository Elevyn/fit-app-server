#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Análisis de Sentimientos usando solo NLTK
Sin dependencias de DeepSeek o APIs externas
"""

import nltk
from nltk.sentiment import SentimentIntensityAnalyzer
from nltk.tokenize import sent_tokenize, word_tokenize
from nltk.corpus import stopwords
from nltk.stem import SnowballStemmer
from collections import Counter
import re
import json

# Descargar recursos necesarios de NLTK
try:
    nltk.download('vader_lexicon', quiet=True)
    nltk.download('punkt', quiet=True)
    nltk.download('stopwords', quiet=True)
    nltk.download('punkt_tab', quiet=True)
except:
    print("⚠️ Error descargando recursos de NLTK")

class AnalizadorSentimientosNLTK:
    def __init__(self):
        """Inicializa el analizador de sentimientos usando solo NLTK"""
        self.sia = SentimentIntensityAnalyzer()
        self.stemmer = SnowballStemmer('spanish')
        
        # Diccionario de emociones en español
        self.diccionario_emociones = {
            'alegría': [
                'feliz', 'contento', 'alegre', 'gozoso', 'dichoso', 'satisfecho',
                'entusiasmado', 'emocionado', 'eufórico', 'radiante', 'optimista',
                'esperanzado', 'motivado', 'inspirado', 'excelente', 'maravilloso',
                'genial', 'fantástico', 'increíble', 'perfecto', 'ideal'
            ],
            'tristeza': [
                'triste', 'melancólico', 'deprimido', 'desanimado', 'abatido',
                'desconsolado', 'afligido', 'pesaroso', 'decepcionado', 'frustrado',
                'insatisfecho', 'pésimo', 'horrible', 'malo', 'deficiente',
                'perdida', 'fracaso', 'desilusión', 'desesperanza'
            ],
            'ira': [
                'enojado', 'furioso', 'irritado', 'molesto', 'indignado',
                'exasperado', 'airado', 'colérico', 'rabioso', 'frustrante',
                'desmotivador', 'tenso', 'tóxico', 'hostil', 'estresante',
                'competitivo', 'arbitrario', 'injusto', 'conflictos'
            ],
            'miedo': [
                'miedoso', 'temeroso', 'asustado', 'aterrorizado', 'nervioso',
                'ansioso', 'preocupado', 'inquieto', 'intranquilo', 'incertidumbre',
                'estrés', 'presión', 'tensión', 'pánico', 'terror'
            ],
            'sorpresa': [
                'sorprendido', 'asombrado', 'impresionado', 'impactado',
                'deslumbrado', 'maravillado', 'increíble', 'inesperado',
                'inesperadamente', 'repentinamente', 'de repente'
            ],
            'disgusto': [
                'disgustado', 'repugnado', 'asqueado', 'rechazado',
                'desagradable', 'repulsivo', 'nauseabundo', 'ofensivo'
            ],
            'confianza': [
                'confiado', 'seguro', 'tranquilo', 'sereno', 'estable',
                'firme', 'sólido', 'recomiendo', 'apoyo', 'estabilidad'
            ]
        }
        
        # Palabras de negación
        self.negaciones = ['no', 'nunca', 'jamás', 'tampoco', 'nada', 'ningún', 'ninguna']
        
        # Stopwords en español
        try:
            self.stop_words = set(stopwords.words('spanish'))
        except:
            self.stop_words = set(['el', 'la', 'de', 'que', 'y', 'a', 'en', 'un', 'es', 'se', 'no', 'te', 'lo', 'le', 'da', 'su', 'por', 'son', 'con', 'para', 'al', 'del', 'los', 'las', 'una', 'como', 'más', 'pero', 'sus', 'me', 'ya', 'muy', 'sin', 'sobre', 'también', 'hasta', 'desde', 'está', 'han', 'están', 'ser', 'tiene', 'todo', 'esta', 'estos', 'estas', 'cada', 'donde', 'cuando', 'todo', 'todos', 'todas', 'otro', 'otra', 'otros', 'otras', 'mismo', 'misma', 'mismos', 'mismas', 'poco', 'poca', 'pocos', 'pocas', 'mucho', 'mucha', 'muchos', 'muchas', 'todo', 'toda', 'todos', 'todas', 'alguno', 'alguna', 'algunos', 'algunas', 'ninguno', 'ninguna', 'ningunos', 'ningunas'])
    
    def limpiar_texto(self, texto):
        """Limpia y preprocesa el texto"""
        # Convertir a minúsculas
        texto = texto.lower()
        
        # Remover caracteres especiales pero mantener acentos
        texto = re.sub(r'[^\w\sáéíóúüñ]', ' ', texto)
        
        # Remover espacios extra
        texto = re.sub(r'\s+', ' ', texto).strip()
        
        return texto
    
    def analizar_sentimiento_vader(self, texto):
        """Analiza el sentimiento usando VADER de NLTK"""
        try:
            # VADER funciona mejor en inglés, pero podemos usarlo como base
            scores = self.sia.polarity_scores(texto)
            return scores
        except Exception as e:
            print(f"Error en análisis VADER: {e}")
            return {'neg': 0.0, 'neu': 1.0, 'pos': 0.0, 'compound': 0.0}
    
    def detectar_emociones_lexico(self, texto):
        """Detecta emociones usando análisis léxico en español"""
        texto_limpio = self.limpiar_texto(texto)
        palabras = word_tokenize(texto_limpio, language='spanish')
        
        # Filtrar stopwords
        palabras_filtradas = [palabra for palabra in palabras if palabra not in self.stop_words]
        
        emociones_detectadas = Counter()
        palabras_emocionales = []
        
        for palabra in palabras_filtradas:
            # Buscar la palabra en el diccionario de emociones
            for emocion, palabras_emocion in self.diccionario_emociones.items():
                if palabra in palabras_emocion:
                    emociones_detectadas[emocion] += 1
                    palabras_emocionales.append((palabra, emocion))
        
        return emociones_detectadas, palabras_emocionales
    
    def analizar_negaciones(self, texto):
        """Analiza el impacto de las negaciones en el sentimiento"""
        oraciones = sent_tokenize(texto, language='spanish')
        sentimiento_ajustado = []
        
        for oracion in oraciones:
            palabras = word_tokenize(oracion.lower(), language='spanish')
            tiene_negacion = any(neg in palabras for neg in self.negaciones)
            
            # Si hay negación, invertir el sentimiento
            if tiene_negacion:
                sentimiento_ajustado.append('negativo')
            else:
                sentimiento_ajustado.append('positivo')
        
        return sentimiento_ajustado
    
    def analizar_sentimiento_completo(self, texto):
        """Análisis completo de sentimientos usando múltiples técnicas de NLTK"""
        print(f"🔍 Analizando texto: {texto[:100]}...")
        
        # 1. Análisis con VADER (aunque esté en inglés, da una base)
        scores_vader = self.analizar_sentimiento_vader(texto)
        
        # 2. Análisis léxico de emociones en español
        emociones_lexico, palabras_emocionales = self.detectar_emociones_lexico(texto)
        
        # 3. Análisis de negaciones
        sentimientos_negaciones = self.analizar_negaciones(texto)
        
        # 4. Análisis por oraciones
        oraciones = sent_tokenize(texto, language='spanish')
        analisis_oraciones = []
        
        for i, oracion in enumerate(oraciones):
            emociones_oracion, _ = self.detectar_emociones_lexico(oracion)
            sentimiento_negacion = sentimientos_negaciones[i] if i < len(sentimientos_negaciones) else 'neutral'
            
            analisis_oraciones.append({
                'oracion': oracion.strip(),
                'emociones': dict(emociones_oracion),
                'sentimiento_negacion': sentimiento_negacion
            })
        
        # Determinar sentimiento general
        sentimiento_general = self.determinar_sentimiento_general(
            scores_vader, emociones_lexico, sentimientos_negaciones
        )
        
        # Resultado final
        resultado = {
            'texto_original': texto,
            'sentimiento_general': sentimiento_general,
            'scores_vader': scores_vader,
            'emociones_detectadas': dict(emociones_lexico),
            'palabras_emocionales': palabras_emocionales,
            'analisis_oraciones': analisis_oraciones,
            'total_oraciones': len(oraciones),
            'metodo': 'NLTK puro (sin APIs externas)'
        }
        
        return resultado
    
    def determinar_sentimiento_general(self, scores_vader, emociones_lexico, sentimientos_negaciones):
        """Determina el sentimiento general basado en múltiples indicadores"""
        
        # Peso de emociones positivas vs negativas
        emociones_positivas = emociones_lexico.get('alegría', 0) + emociones_lexico.get('sorpresa', 0) + emociones_lexico.get('confianza', 0)
        emociones_negativas = emociones_lexico.get('tristeza', 0) + emociones_lexico.get('ira', 0) + emociones_lexico.get('miedo', 0) + emociones_lexico.get('disgusto', 0)
        
        # Análisis de negaciones
        negaciones_negativas = sentimientos_negaciones.count('negativo')
        negaciones_positivas = sentimientos_negaciones.count('positivo')
        
        # Score compuesto de VADER
        compound_score = scores_vader.get('compound', 0)
        
        # Lógica de decisión
        if emociones_positivas > emociones_negativas and compound_score > 0.1:
            return 'positivo'
        elif emociones_negativas > emociones_positivas and compound_score < -0.1:
            return 'negativo'
        elif negaciones_negativas > negaciones_positivas:
            return 'negativo'
        elif negaciones_positivas > negaciones_negativas:
            return 'positivo'
        else:
            return 'neutral'
    
    def generar_reporte(self, resultado):
        """Genera un reporte detallado del análisis"""
        print("\n" + "="*60)
        print("📊 REPORTE DE ANÁLISIS DE SENTIMIENTOS (NLTK)")
        print("="*60)
        
        print(f"\n📝 Texto analizado: {resultado['texto_original'][:100]}...")
        print(f"🎯 Sentimiento general: {resultado['sentimiento_general'].upper()}")
        print(f"📊 Método utilizado: {resultado['metodo']}")
        
        print(f"\n🔍 Scores VADER:")
        scores = resultado['scores_vader']
        print(f"   • Negativo: {scores['neg']:.3f}")
        print(f"   • Neutral: {scores['neu']:.3f}")
        print(f"   • Positivo: {scores['pos']:.3f}")
        print(f"   • Compuesto: {scores['compound']:.3f}")
        
        print(f"\n😊 Emociones detectadas:")
        emociones = resultado['emociones_detectadas']
        if emociones:
            for emocion, cantidad in emociones.items():
                print(f"   • {emocion.capitalize()}: {cantidad}")
        else:
            print("   • No se detectaron emociones específicas")
        
        print(f"\n💬 Análisis por oraciones ({resultado['total_oraciones']} oraciones):")
        for i, analisis in enumerate(resultado['analisis_oraciones'][:3]):  # Mostrar solo las primeras 3
            print(f"\n   Oración {i+1}: {analisis['oracion'][:80]}...")
            print(f"   Sentimiento: {analisis['sentimiento_negacion']}")
            if analisis['emociones']:
                print(f"   Emociones: {', '.join(analisis['emociones'].keys())}")
        
        if resultado['total_oraciones'] > 3:
            print(f"   ... y {resultado['total_oraciones'] - 3} oraciones más")
        
        print("\n" + "="*60)
        
        return resultado

def probar_analizador():
    """Función para probar el analizador con diferentes textos"""
    analizador = AnalizadorSentimientosNLTK()
    
    # Textos de prueba
    textos_prueba = [
        "Estoy muy contento con el trabajo que estoy realizando. Es excelente y me siento motivado.",
        "La situación es muy frustrante y estresante. No encuentro solución a los problemas.",
        "El ambiente laboral es tóxico y hostil. Me siento decepcionado y triste.",
        "Todo está perfecto. No tengo quejas y me siento muy satisfecho con los resultados.",
        "No me gusta nada de lo que está pasando. Es horrible y pésimo.",
        "El proyecto es interesante pero tengo algunas preocupaciones sobre el futuro.",
        "¡Increíble! No puedo creer lo bien que salió todo. Estoy muy emocionado.",
        "La reunión fue decepcionante. No se resolvió nada y perdimos tiempo.",
        "Me siento confiado y seguro de que todo saldrá bien. Es una excelente oportunidad.",
        "Hay mucha incertidumbre y ansiedad. No sé qué va a pasar mañana."
    ]
    
    print("🧪 INICIANDO PRUEBAS DEL ANALIZADOR DE SENTIMIENTOS NLTK")
    print("="*70)
    
    for i, texto in enumerate(textos_prueba, 1):
        print(f"\n🔬 PRUEBA {i}/10")
        resultado = analizador.analizar_sentimiento_completo(texto)
        analizador.generar_reporte(resultado)
        
        # Pausa entre pruebas (comentada para ejecución automática)
        # input("\n⏸️  Presiona Enter para continuar con la siguiente prueba...")
        print("\n⏸️  Continuando con la siguiente prueba...")
    
    print("\n✅ PRUEBAS COMPLETADAS")
    print("="*70)

if __name__ == "__main__":
    probar_analizador()
