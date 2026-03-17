#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Analizador de Emociones usando solo NLTK
Reemplazo directo para el analizador que usa DeepSeek
"""

import nltk
from nltk.sentiment import SentimentIntensityAnalyzer
from nltk.tokenize import sent_tokenize, word_tokenize
from nltk.corpus import stopwords
from collections import Counter
import re

# Descargar recursos necesarios de NLTK
try:
    nltk.download('vader_lexicon', quiet=True)
    nltk.download('punkt', quiet=True)
    nltk.download('stopwords', quiet=True)
    nltk.download('punkt_tab', quiet=True)
except:
    print("⚠️ Error descargando recursos de NLTK")

class AnalizadorEmocionesNLTK:
    """
    Analizador de emociones que reemplaza al que usa DeepSeek
    Compatible con la interfaz existente
    """
    
    def __init__(self):
        """Inicializa el analizador de emociones usando solo NLTK"""
        self.sia = SentimentIntensityAnalyzer()
        
        # Diccionario de emociones en español (compatible con el sistema existente)
        self.diccionario_emociones = {
            'miedo': [
                'miedoso', 'temeroso', 'asustado', 'aterrorizado', 'nervioso',
                'ansioso', 'preocupado', 'inquieto', 'intranquilo', 'incertidumbre',
                'estrés', 'presión', 'tensión', 'pánico', 'terror', 'ansiedad',
                'preocupación', 'incertidumbre', 'miedo', 'estrés', 'presión', 'tensión'
            ],
            'sorpresa': [
                'sorprendido', 'asombrado', 'impresionado', 'impactado',
                'deslumbrado', 'maravillado', 'increíble', 'inesperado',
                'inesperadamente', 'repentinamente', 'de repente', 'increíble'
            ],
            'asco': [
                'disgustado', 'repugnado', 'asqueado', 'rechazado',
                'desagradable', 'repulsivo', 'nauseabundo', 'ofensivo', 'disgusto'
            ],
            'ira': [
                'enojado', 'furioso', 'irritado', 'molesto', 'indignado',
                'exasperado', 'airado', 'colérico', 'rabioso', 'frustrante',
                'desmotivador', 'tenso', 'tóxico', 'hostil', 'estresante',
                'competitivo', 'arbitrario', 'injusto', 'conflictos', 'frustrante',
                'desmotivador', 'tenso', 'tóxico', 'hostil', 'estresante'
            ],
            'desprecio': [
                'despreciativo', 'despectivo', 'menosprecio', 'desdén',
                'arrogancia', 'soberbia', 'altivez', 'desprecio'
            ],
            'alegria': [
                'feliz', 'contento', 'alegre', 'gozoso', 'dichoso', 'satisfecho',
                'entusiasmado', 'emocionado', 'eufórico', 'radiante', 'optimista',
                'esperanzado', 'motivado', 'inspirado', 'excelente', 'maravilloso',
                'genial', 'fantástico', 'increíble', 'perfecto', 'ideal', 'contento',
                'alegre', 'gozoso', 'dichoso', 'satisfecho', 'entusiasmado', 'emocionado'
            ],
            'tristeza': [
                'triste', 'melancólico', 'deprimido', 'desanimado', 'abatido',
                'desconsolado', 'afligido', 'pesaroso', 'decepcionado', 'frustrado',
                'insatisfecho', 'pésimo', 'horrible', 'malo', 'deficiente',
                'perdida', 'fracaso', 'desilusión', 'desesperanza', 'decepcionante',
                'insatisfecho', 'pésimo', 'horrible', 'malo', 'deficiente'
            ]
        }
        
        # Palabras de negación
        self.negaciones = ['no', 'nunca', 'jamás', 'tampoco', 'nada', 'ningún', 'ninguna']
        
        # Stopwords en español
        try:
            self.stop_words = set(stopwords.words('spanish'))
        except:
            self.stop_words = set(['el', 'la', 'de', 'que', 'y', 'a', 'en', 'un', 'es', 'se', 'no', 'te', 'lo', 'le', 'da', 'su', 'por', 'son', 'con', 'para', 'al', 'del', 'los', 'las', 'una', 'como', 'más', 'pero', 'sus', 'me', 'ya', 'muy', 'sin', 'sobre', 'también', 'hasta', 'desde', 'está', 'han', 'están', 'ser', 'tiene', 'todo', 'esta', 'estos', 'estas', 'cada', 'donde', 'cuando', 'todo', 'todos', 'todas', 'otro', 'otra', 'otros', 'otras', 'mismo', 'misma', 'mismos', 'mismas', 'poco', 'poca', 'pocos', 'pocas', 'mucho', 'mucha', 'muchos', 'muchas', 'todo', 'toda', 'todos', 'todas', 'alguno', 'alguna', 'algunos', 'algunas', 'ninguno', 'ninguna', 'ningunos', 'ningunas'])
    
    def cargar_historial(self):
        """
        Método compatible con la interfaz existente
        No hace nada ya que no necesitamos historial para NLTK
        """
        pass
    
    def hacer_preguntas(self, texto):
        """
        Método principal que reemplaza al analizador de DeepSeek
        Retorna una lista de emociones detectadas
        """
        try:
            # Limpiar el texto
            texto_limpio = self.limpiar_texto(texto)
            
            # Tokenizar
            palabras = word_tokenize(texto_limpio, language='spanish')
            palabras_filtradas = [palabra for palabra in palabras if palabra not in self.stop_words]
            
            # Detectar emociones
            emociones_detectadas = Counter()
            
            for palabra in palabras_filtradas:
                for emocion, palabras_emocion in self.diccionario_emociones.items():
                    if palabra in palabras_emocion:
                        emociones_detectadas[emocion] += 1
            
            # Análisis de sentimiento con VADER
            scores = self.sia.polarity_scores(texto)
            
            # Análisis de negaciones
            oraciones = sent_tokenize(texto, language='spanish')
            tiene_negaciones = any(any(neg in oracion.lower() for neg in self.negaciones) for oracion in oraciones)
            
            # Determinar emociones finales basadas en múltiples factores
            emociones_finales = self.determinar_emociones_finales(
                emociones_detectadas, scores, tiene_negaciones, texto
            )
            
            # Convertir a lista de strings (formato esperado)
            emociones_lista = [emocion for emocion in emociones_finales if emociones_finales[emocion] > 0]
            
            # Si no se detectaron emociones específicas, usar análisis de sentimiento general
            if not emociones_lista:
                emociones_lista = self.emociones_por_sentimiento_general(scores, tiene_negaciones)
            
            print(f"🔍 NLTK - Emociones detectadas: {', '.join(emociones_lista)}")
            return emociones_lista
            
        except Exception as e:
            print(f"❌ Error en análisis NLTK: {e}")
            return ['neutral']  # Emoción por defecto
    
    def limpiar_texto(self, texto):
        """Limpia y preprocesa el texto"""
        texto = texto.lower()
        texto = re.sub(r'[^\w\sáéíóúüñ]', ' ', texto)
        texto = re.sub(r'\s+', ' ', texto).strip()
        return texto
    
    def determinar_emociones_finales(self, emociones_detectadas, scores, tiene_negaciones, texto):
        """Determina las emociones finales basadas en múltiples indicadores"""
        emociones_finales = Counter()
        
        # Agregar emociones detectadas por léxico
        for emocion, cantidad in emociones_detectadas.items():
            emociones_finales[emocion] += cantidad
        
        # Ajustar basado en sentimiento VADER
        compound_score = scores.get('compound', 0)
        
        if compound_score < -0.1:  # Sentimiento negativo
            if 'ira' not in emociones_finales and 'tristeza' not in emociones_finales:
                # Si no hay emociones negativas específicas, agregar tristeza
                emociones_finales['tristeza'] += 1
        elif compound_score > 0.1:  # Sentimiento positivo
            if 'alegria' not in emociones_finales:
                # Si no hay alegría específica, agregarla
                emociones_finales['alegria'] += 1
        
        # Ajustar por negaciones
        if tiene_negaciones:
            # Las negaciones pueden indicar frustración o tristeza
            if 'ira' not in emociones_finales and 'tristeza' not in emociones_finales:
                emociones_finales['tristeza'] += 1
        
        return emociones_finales
    
    def emociones_por_sentimiento_general(self, scores, tiene_negaciones):
        """Determina emociones basadas solo en sentimiento general cuando no hay detección léxica"""
        compound_score = scores.get('compound', 0)
        
        if compound_score < -0.2:
            if tiene_negaciones:
                return ['ira', 'tristeza']
            else:
                return ['tristeza']
        elif compound_score > 0.2:
            return ['alegria']
        else:
            return ['neutral']

# Función de compatibilidad para reemplazar directamente en el código existente
def analizar_emociones_nltk(respuesta):
    """
    Función de compatibilidad que reemplaza analizarEmociones()
    Uso: emocion = analizar_emociones_nltk(respuesta)
    """
    if isinstance(respuesta, dict) and 'respuesta' in respuesta:
        texto = respuesta['respuesta']
    elif isinstance(respuesta, str):
        texto = respuesta
    else:
        print("❌ Formato de respuesta no válido")
        return ['neutral']
    
    analizador = AnalizadorEmocionesNLTK()
    analizador.cargar_historial()  # Compatibilidad
    emociones = analizador.hacer_preguntas(texto)
    
    return emociones

# Instancia global para compatibilidad
analizador_nltk = AnalizadorEmocionesNLTK()

def probar_compatibilidad():
    """Prueba la compatibilidad con el sistema existente"""
    print("🧪 PROBANDO COMPATIBILIDAD CON SISTEMA EXISTENTE")
    print("="*60)
    
    # Simular respuestas como las que llegan al sistema
    respuestas_prueba = [
        {'respuesta': 'Estoy muy contento con el trabajo que estoy realizando. Es excelente y me siento motivado.'},
        {'respuesta': 'La situación es muy frustrante y estresante. No encuentro solución a los problemas.'},
        {'respuesta': 'El ambiente laboral es tóxico y hostil. Me siento decepcionado y triste.'},
        {'respuesta': 'Todo está perfecto. No tengo quejas y me siento muy satisfecho con los resultados.'},
        {'respuesta': 'No me gusta nada de lo que está pasando. Es horrible y pésimo.'}
    ]
    
    for i, respuesta in enumerate(respuestas_prueba, 1):
        print(f"\n🔬 PRUEBA {i}/5")
        print(f"📝 Texto: {respuesta['respuesta']}")
        
        # Usar la función de compatibilidad
        emociones = analizar_emociones_nltk(respuesta)
        
        print(f"😊 Emociones detectadas: {', '.join(emociones)}")
        print("-" * 40)
    
    print("\n✅ PRUEBAS DE COMPATIBILIDAD COMPLETADAS")

if __name__ == "__main__":
    probar_compatibilidad()

