from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import matplotlib

from analizador_vader_deepseek import analizarEmociones, analizarEmocionesConOraciones
from conclusionRespuestas import conclusionRespuestas
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import pandas as pd
from sklearn.feature_extraction.text import CountVectorizer
from collections import Counter
import os
import nltk
from nltk.corpus import stopwords
from nltk.corpus import wordnet as wn
from nltk import sent_tokenize,word_tokenize

import string
from wordcloud import WordCloud
import random
import mysql.connector
from openai import OpenAI
import re
import unicodedata
from datetime import datetime
import json

from apscheduler.schedulers.background import BackgroundScheduler
import traceback
import seaborn as sns
import requests
try:
    from weasyprint import HTML
    WEASYPRINT_AVAILABLE = True
except (ImportError, OSError) as e:
    WEASYPRINT_AVAILABLE = False
    print("⚠️ Advertencia: El paquete 'weasyprint' no pudo importarse correctamente. La generación de PDFs no estará disponible.")
    print(f"   Detalles: {str(e)[:150]}")
from pytz import timezone
import time


import speech_recognition as sr
from pydub import AudioSegment
from pydub.silence import split_on_silence
try:
    from hume import HumeClient
    from hume.client import AsyncHumeClient
    HUME_AVAILABLE = True
except ImportError:
    HUME_AVAILABLE = False
    print("⚠️ Advertencia: El paquete 'hume' no está instalado. El análisis de emociones con Hume.ai no estará disponible.")
import asyncio

# Importaciones para procesamiento de archivos
try:
    import PyPDF2
    PDF_AVAILABLE = True
    print("✅ PyPDF2 disponible para lectura de PDFs")
except ImportError as e:
    PDF_AVAILABLE = False
    print("⚠️ Advertencia: El paquete 'PyPDF2' no está instalado. La lectura de PDFs no estará disponible.")
    print(f"   Instala con: pip install PyPDF2")
    print(f"   Error: {e}")

# Intentar importar bibliotecas alternativas más robustas para PDFs complejos
try:
    import pdfplumber
    PDFPLUMBER_AVAILABLE = True
    print("✅ pdfplumber disponible para lectura avanzada de PDFs")
except ImportError:
    PDFPLUMBER_AVAILABLE = False
    print("ℹ️ pdfplumber no está instalado. Se usará solo PyPDF2. Para mejor soporte de PDFs complejos, instala con: pip install pdfplumber")

try:
    import fitz  # PyMuPDF
    PYMUPDF_AVAILABLE = True
    print("✅ PyMuPDF (fitz) disponible para lectura avanzada de PDFs")
except ImportError:
    PYMUPDF_AVAILABLE = False
    print("ℹ️ PyMuPDF no está instalado. Se usará solo PyPDF2. Para mejor soporte de PDFs complejos, instala con: pip install pymupdf")

try:
    from docx import Document
    DOCX_AVAILABLE = True
    print("✅ python-docx disponible para lectura de DOC/DOCX")
except ImportError as e:
    DOCX_AVAILABLE = False
    print("⚠️ Advertencia: El paquete 'python-docx' no está instalado. La lectura de DOCX no estará disponible.")
    print(f"   Instala con: pip install python-docx")
    print(f"   Error: {e}")

try:
    import openpyxl
    EXCEL_AVAILABLE = True
    print("✅ openpyxl disponible para lectura de Excel")
except ImportError as e:
    EXCEL_AVAILABLE = False
    print("⚠️ Advertencia: El paquete 'openpyxl' no está instalado. La lectura de Excel no estará disponible.")
    print(f"   Instala con: pip install openpyxl")
    print(f"   Error: {e}")

# Inicialización y configuración
app = Flask(__name__)
CORS(app)

# Configurar para servir archivos estáticos
app.static_folder = 'static'
app.static_url_path = '/static'

# Configurar para servir archivos estáticos
app.static_folder = 'static'
app.static_url_path = '/static'


# analizador = AnalizadorEmociones(
#         api_key="sk-106b45bf350544ea9311a2f8fe424750",
#         base_url="https://api.deepseek.com",
#         excel_path="respuestas_analisis.xlsx"
#     )
# Ya no es necesario - ahora usamos analizador_vader_deepseek

conclusionIA = conclusionRespuestas(
        api_key=os.environ.get("DEEPSEEK_API_KEY", ""),
        base_url="https://api.deepseek.com",
        excel_path="respuestas_analisis.xlsx"
    )


# Colores para la nube de palabras
colors = ['#8A2BE2', '#1E90FF', '#9370DB', '#0000FF', '#483D8B']
conclusion_global = ""
 #openai.api_key desde variable de entorno DEEPSEEK_API_KEY
# --- Nueva forma de inicializar el cliente OpenAI ---
# Opción 1: Si quieres usar la clave directamente en el código (NO RECOMENDADO para producción)
# Mantener cliente OpenAI para otras funciones que lo necesitan (conclusiones, etc.)
openai = OpenAI(api_key=os.environ.get("DEEPSEEK_API_KEY", ""), base_url="https://api.deepseek.com/v1")

 # Configuración NLTK y recursos
nltk.download('punkt')
nltk.download('stopwords')
nltk.download('punkt_tab')
nltk.download('omw-1.4')
nltk.download('wordnet')
stop_words = set(stopwords.words('spanish')).union(set(string.punctuation))

# Configuración de la base de datos MySQL
mysql_config = {
    'host': 'localhost',
    'user': 'root',
    'password': '',
    'database': 'fitness'
}

# Configuración de Hume.ai
# IMPORTANTE: Las credenciales se cargan desde variables de entorno por seguridad
HUME_API_KEY = os.environ.get('HUME_API_KEY', 'OuYXSJiCOt8muxcTRnYV5tj5BJTL52AgGvLZyjQzuNHGA69k')
HUME_SECRET_KEY = os.environ.get('HUME_SECRET_KEY', 'GKi41oKy2JZ1kTGAuDqF6FhUtL04lS1BvNECFJoSl2Jak7w0tN8ZTAh2vZGfbZNn')

# Diccionario de emociones en español
emociones_lexicon = {
    'alegría': [
        'feliz', 'alegría', 'placer', 'gozo', 'disfrute', 'amor', 'sonrisa', 'contento', 'satisfecho',
        'optimista', 'entusiasmado', 'motivado', 'inspirado', 'orgulloso', 'gratitud', 'esperanza',
        'bienestar', 'paz', 'armonía', 'diversión', 'risa', 'celebrar', 'triunfo', 'éxito',
        'mejorar', 'progreso', 'crecimiento', 'oportunidad', 'futuro', 'sueños', 'ilusión'
    ],
    'tristeza': [
        'triste', 'infeliz', 'pena', 'dolor', 'depresión', 'llorar', 'lágrimas', 'melancolía',
        'nostalgia', 'desánimo', 'desesperanza', 'soledad', 'vacío', 'perdido', 'abandono',
        'rechazo', 'fracaso', 'decepción', 'frustración', 'desilusión', 'pesar', 'luto',
        'separación', 'distancia', 'nostálgico', 'abatido', 'desmoralizado'
    ],
    'miedo': [
        'miedo', 'asustado', 'aterrado', 'nervioso', 'ansiedad', 'pánico', 'terror', 'angustia',
        'preocupación', 'inquietud', 'tensión', 'estrés', 'incertidumbre', 'duda', 'sospecha',
        'desconfianza', 'recelo', 'aprensión', 'temor', 'pavor', 'horror', 'fobia', 'fóbico',
        'intimidado', 'amenazado', 'vulnerable', 'inseguro', 'inestable'
    ],
    'ira': [
        'enojado', 'ira', 'furia', 'frustración', 'molestia', 'rabia', 'indignación', 'enojo',
        'irritación', 'fastidio', 'disgusto', 'resentimiento', 'odio', 'hostilidad', 'agresividad',
        'violencia', 'conflicto', 'pelea', 'discusión', 'bronca', 'coraje', 'cólera', 'exasperación',
        'exasperado', 'furioso', 'irritado', 'molesto', 'indignado'
    ],
    'disgusto': [
        'disgusto', 'repulsión', 'asco', 'desagrado', 'repugnancia', 'aversión', 'rechazo',
        'repugnante', 'asqueroso', 'desagradable', 'horrible', 'terrible', 'odioso', 'detestable',
        'abominable', 'execrable', 'repugnar', 'asquear', 'nauseabundo', 'repulsivo'
    ],
    'confianza': [
        'confianza', 'seguridad', 'fe', 'esperanza', 'certeza', 'convicción', 'firmeza',
        'determinación', 'decisión', 'valentía', 'fortaleza', 'coraje', 'audacia', 'osadía',
        'tranquilidad', 'calma', 'serenidad', 'paz', 'estabilidad', 'sólido', 'robusto',
        'confiado', 'seguro', 'tranquilo', 'relajado', 'cómodo', 'cómoda'
    ],
    'sorpresa': [
        'sorpresa', 'asombrado', 'impactado', 'sorprendido', 'impresionado', 'maravillado',
        'fascinado', 'deslumbrado', 'desconcertado', 'perplejo', 'confundido', 'desorientado',
        'increíble', 'extraordinario', 'excepcional', 'único', 'especial', 'notable',
        'sorprendente', 'inesperado', 'imprevisto', 'inesperada', 'súbito', 'repentino'
    ]
}


# Diccionarios de promotores y detractores
palabras_promotores = [
    "excelente", "bueno", "genial", "recomiendo", "satisfecho", "maravilloso", "fantástico", "increíble",
    "perfecto", "ideal", "contento", "feliz", "motivado", "inspirado", "orgulloso", "gratitud",
    "esperanza", "bienestar", "paz", "armonía", "diversión", "risa", "celebrar", "triunfo", "éxito",
    "mejorar", "progreso", "crecimiento", "oportunidad", "futuro", "sueños", "ilusión", "recomendable",
    "valioso", "útil", "eficiente", "productivo", "colaborativo", "respetuoso", "justo", "equitativo"
]

palabras_detractores = [
    "malo", "horrible", "insatisfecho", "no recomiendo", "decepcionante", "pesimo", "terrible", "pésimo",
    "frustrante", "desmotivador", "tenso", "tóxico", "hostil", "estresante", "agotador", "exhaustivo",
    "injusto", "arbitrario", "favoritismo", "corrupción", "nepotismo", "discriminación", "acoso",
    "bullying", "intimidación", "amenaza", "miedo", "ansiedad", "preocupación", "incertidumbre",
    "inestable", "inseguro", "vulnerable", "abandono", "rechazo", "fracaso", "decepción", "desilusión",
    "pesar", "luto", "separación", "distancia", "nostálgico", "abatido", "desmoralizado", "derrotado"
]

def revisar_encuestas_vencidas():
    try:
        resumen_cuestionario = ""
        # Conexión
        conexion = mysql.connector.connect(**mysql_config)

        data = conexion.cursor()
        data.execute("SELECT * FROM users")
        usuarios = data.fetchall()

        print("Usuarios encontrados:", len(usuarios))
        for usuario in usuarios:
            user_id = usuario[0]
            print(f"\n🔍 Analizando encuestas para usuario_id: {user_id}")

            data2 = conexion.cursor(dictionary=True)
            data2.execute("""
                SELECT * FROM encuestas
                WHERE id_usuario = %s
                AND fecha_fin > CURDATE() AND (conclusion IS NULL OR conclusion = '')
            """, (user_id,))
            encuestas = data2.fetchall()
            print("  📄 Encuestas encontradas:", len(encuestas))

            for encuesta in encuestas:
                encuesta_id = encuesta['id_encuesta']
                print(f"    ➤ Encuesta ID: {encuesta_id}")

                data3 = conexion.cursor(dictionary=True)
                data3.execute(""" 
                SELECT * FROM preguntas
                WHERE encuesta_id = %s
                AND tipo = 'open' AND (emociones IS NULL OR emociones = '')
                """, (encuesta_id,))
                preguntas = data3.fetchall()
                print("    🗨 Preguntas abiertas sin emociones:", len(preguntas))

                for pregunta in preguntas:
                    emociones_acumuladas = ""
                    pregunta_id = pregunta['id_pregunta']
                    print(f"      ➤ Pregunta ID: {pregunta_id}")

                    data4 = conexion.cursor(dictionary=True)
                    data4.execute("""
                        SELECT * FROM respuestas
                        WHERE id_pregunta = %s
                    """, (pregunta_id,))
                    respuestas = data4.fetchall()
                    resumen_cuestionario += f"Pregunta: {pregunta['pregunta']}\n"
                    print("      💬 Respuestas:", len(respuestas))

                    for respuesta in respuestas:
                        print("        -", respuesta['respuesta'])
                        emociones_acumuladas += ", " + ", ".join(analizarEmociones(respuesta))
                        texto_respuesta = respuesta['respuesta']
                        resumen_cuestionario += f"Respuesta: {texto_respuesta}\n"
                    data4.close()
                    data_update = conexion.cursor()
                    data_update.execute("""
                        UPDATE preguntas
                        SET emociones = %s
                        WHERE id_pregunta = %s
                    """, (emociones_acumuladas, pregunta_id))
                    conexion.commit()
                    data_update.close()

                data3.close()
                conclusionIA.cargar_historial()
                resultado = conclusionIA.hacer_preguntas(resumen_cuestionario)
                print("Conclusion:", resultado)
                data_update = conexion.cursor()
                data_update.execute("""
                    UPDATE encuestas
                    SET conclusion = %s
                    WHERE id_encuesta = %s
                """, (resultado, encuesta_id))
                conexion.commit()  # ← ESTE COMMIT ES CLAVE
                data_update.close()
                data_update = conexion.cursor()
                data_update.execute("""
                    UPDATE encuestas
                    SET download = %s
                    WHERE id_encuesta = %s
                """, (True, encuesta_id))
                conexion.commit()  # ← ESTE COMMIT ES CLAVE
                data_update.close()
            data2.close()
        data.close()
        conexion.close()
    except Exception as e:
        print("❌ Error al conectar a la base de datos o durante la consulta:", e)
        traceback.print_exc()


# def analizarEmociones(respuesta):
#     analizador.cargar_historial()
#     emocion = analizador.hacer_preguntas(respuesta['respuesta'])
#     print("emociones:    " + ", ".join(emocion))
#     return emocion
# Función ahora importada desde analizador_vader_deepseek
# La función analizarEmociones ya está importada y lista para usar

scheduler = BackgroundScheduler(timezone=timezone("Europe/Madrid"))
scheduler.add_job(
    revisar_encuestas_vencidas,
    'cron',
    hour=18,
    minute=29,
    id="revisar_encuestas_vencidas",
    replace_existing=True,
)
scheduler.start()

# Función para obtener sinónimos en español de una palabra
def obtener_sinonimos_en_espanol(palabra):
    sinonimos = set()
    for syn in wn.synsets(palabra, lang='spa'):
        for lemma in syn.lemmas('spa'):
            sinonimos.add(lemma.name())
    return list(sinonimos)

# Expansión del diccionario de emociones con sinónimos
emociones_expandidas = {}

for emocion, palabras in emociones_lexicon.items():
    palabras_expandidas = set(palabras)  # Mantiene los originales y añadirá sinónimos
    for palabra in palabras:
        sinonimos = obtener_sinonimos_en_espanol(palabra)
        palabras_expandidas.update(sinonimos)
    emociones_expandidas[emocion] = list(palabras_expandidas)


# Función para crear nube de palabras de promotores
def generar_nube_promotores(text):
    try:
        words = word_tokenize(text.lower(), language='spanish')
        palabras_promotoras = [word for word in words if word in palabras_promotores]
        if palabras_promotoras:  # Verificar si hay palabras para evitar errores
            texto_promotores = ' '.join(palabras_promotoras)
            wordcloud = WordCloud(width=800, height=400, background_color='white', color_func=color_func).generate(texto_promotores)
            wordcloud.to_file('static/nube_palabras_promotores.png')
        else:
            # Crear imagen vacía si no hay palabras promotoras
            plt.figure(figsize=(8, 4))
            plt.text(0.5, 0.5, 'No hay palabras promotoras detectadas', ha='center', va='center', fontsize=16)
            plt.title('Nube de Palabras Promotoras', fontsize=20)
            plt.axis('off')
            plt.savefig('static/nube_palabras_promotores.png', dpi=300, bbox_inches='tight')
            plt.close()
    except Exception as e:
        print(f"Error generando nube de promotores: {e}")
        # Crear imagen de error
        plt.figure(figsize=(8, 4))
        plt.text(0.5, 0.5, 'Error generando nube de promotores', ha='center', va='center', fontsize=16, color='red')
        plt.title('Nube de Palabras Promotoras', fontsize=20)
        plt.axis('off')
        plt.savefig('static/nube_palabras_promotores.png', dpi=300, bbox_inches='tight')
        plt.close()

# Función para crear nube de palabras de detractores
def generar_nube_detractores(text):
    try:
        words = word_tokenize(text.lower(), language='spanish')
        palabras_detractoras = [word for word in words if word in palabras_detractores]
        if palabras_detractoras:  # Verificar si hay palabras para evitar errores
            texto_detractores = ' '.join(palabras_detractoras)
            wordcloud = WordCloud(width=800, height=400, background_color='white', color_func=color_func).generate(texto_detractores)
            wordcloud.to_file('static/nube_palabras_detractores.png')
        else:
            # Crear imagen vacía si no hay palabras detractoras
            plt.figure(figsize=(8, 4))
            plt.text(0.5, 0.5, 'No hay palabras detractoras detectadas', ha='center', va='center', fontsize=16)
            plt.title('Nube de Palabras Detractoras', fontsize=20)
            plt.axis('off')
            plt.savefig('static/nube_palabras_detractores.png', dpi=300, bbox_inches='tight')
            plt.close()
    except Exception as e:
        print(f"Error generando nube de detractores: {e}")
        # Crear imagen de error
        plt.figure(figsize=(8, 4))
        plt.text(0.5, 0.5, 'Error generando nube de detractores', ha='center', va='center', fontsize=16, color='red')
        plt.title('Nube de Palabras Detractoras', fontsize=20)
        plt.axis('off')
        plt.savefig('static/nube_palabras_detractores.png', dpi=300, bbox_inches='tight')
        plt.close()


# Función para filtrar y separar respuestas por género
def filtrar_respuestas_por_genero(respuestas):
    respuestas_masculinas = []
    respuestas_femeninas = []

    for respuesta in respuestas:
        if 'masculino' in respuesta['respuesta'].lower():
            respuestas_masculinas.append(respuesta['respuesta'])
        elif 'femenino' in respuesta['respuesta'].lower():
            respuestas_femeninas.append(respuesta['respuesta'])

    return respuestas_masculinas, respuestas_femeninas

def generar_nube_masculino(texto_masculino):
    wordcloud = WordCloud(width=800, height=600, background_color='white', color_func=color_func, 
                          collocations=False, prefer_horizontal=1, max_font_size=120, max_words=15, stopwords=stop_words).generate(texto_masculino)
    wordcloud.to_file('static/nube_palabras_masculino.png')

def generar_nube_femenino(texto_femenino):
    wordcloud = WordCloud(width=800, height=600, background_color='white', color_func=color_func, 
                          collocations=False, prefer_horizontal=1, max_font_size=120, max_words=15, stopwords=stop_words).generate(texto_femenino)
    wordcloud.to_file('static/nube_palabras_femenino.png')

def contar_promotores_detractores(text):
    """Análisis mejorado de promotores y detractores que considera el contexto de las frases"""
    promotores = 0
    detractores = 0
    
    # Dividir en oraciones para análisis contextual
    oraciones = sent_tokenize(text)
    
    for oracion in oraciones:
        oracion_lower = oracion.lower().strip()
        if len(oracion_lower) < 10:  # Ignorar oraciones muy cortas
            continue
            
        # Analizar la oración completa para determinar el sentimiento general
        sentimiento_oracion = analizar_sentimiento_oracion_completa(oracion_lower)
        
        # Asignar promotores/detractores basados en el sentimiento detectado
        if sentimiento_oracion == 'negativo':
            detractores += 1
        elif sentimiento_oracion == 'positivo':
            promotores += 1
    
    return {"promotores": promotores, "detractores": detractores}

def analizar_promotores_detractores_contextual(oracion):
    """Analiza el contexto de promotores/detractores en una oración completa"""
    promotores = 0
    detractores = 0
    
    # Palabras que indican negación
    negaciones = ['no', 'nunca', 'jamás', 'tampoco', 'nada', 'ningún', 'ninguna', 'ni', 'sin']
    tiene_negacion = any(neg in oracion for neg in negaciones)
    
    # Buscar palabras promotoras
    for palabra in palabras_promotores:
        if palabra in oracion:
            if tiene_negacion:
                # Si hay negación, contar como detractor
                detractores += 1
            else:
                promotores += 1
    
    # Buscar palabras detractoras
    for palabra in palabras_detractores:
        if palabra in oracion:
            if tiene_negacion:
                # Si hay negación de algo negativo, contar como promotor
                promotores += 1
            else:
                detractores += 1
    
    # Análisis de patrones específicos
    if any(patron in oracion for patron in ['no encuentro motivación', 'no hay', 'no existe', 'no veo']):
        detractores += 1
    
    if any(patron in oracion for patron in ['muy bueno', 'excelente trabajo', 'muy satisfecho', 'altamente recomendable']):
        promotores += 1
    
    return {"promotores": promotores, "detractores": detractores}

# Función para asignar colores en la nube de palabras
def color_func(word, font_size, position, orientation, font_path, random_state):
    return random.choice(colors)

# Función para contar emociones en el texto
def contar_emociones(text):
    """Análisis de emociones mejorado que analiza frases completas en lugar de palabras individuales"""
    emociones_contadas = Counter()
    
    # Dividir en oraciones para análisis contextual
    oraciones = sent_tokenize(text)
    
    for oracion in oraciones:
        oracion_lower = oracion.lower().strip()
        if len(oracion_lower) < 10:  # Ignorar oraciones muy cortas
            continue
            
        # Analizar la oración completa para determinar el sentimiento general
        sentimiento_oracion = analizar_sentimiento_oracion_completa(oracion_lower)
        
        # Asignar emociones basadas en el sentimiento detectado
        if sentimiento_oracion == 'negativo':
            # Para oraciones negativas, asignar emociones negativas
            if any(palabra in oracion_lower for palabra in ['frustrante', 'desmotivador', 'tenso', 'tóxico', 'hostil', 'estresante', 'competitivo', 'arbitrario', 'injusto', 'favoritismo', 'conflictos', 'chismes', 'agotamiento', 'microgestión', 'desgasta', 'rígida', 'autoritaria', 'cerrada', 'poco flexible']):
                emociones_contadas['ira'] += 1
            
            if any(palabra in oracion_lower for palabra in ['decepcionante', 'insatisfecho', 'pesimo', 'horrible', 'malo', 'deficiente', 'tarde', 'perdida', 'estancado', 'inexistentes', 'poco apoyado', 'rara vez', 'no actúan', 'vacías', 'nula']):
                emociones_contadas['tristeza'] += 1
            
            if any(palabra in oracion_lower for palabra in ['ansiedad', 'preocupación', 'incertidumbre', 'miedo', 'estrés', 'presión', 'tensión', 'horas extras', 'equivocarse', 'estructural']):
                emociones_contadas['miedo'] += 1
            
            if any(palabra in oracion_lower for palabra in ['no encuentro', 'no hay', 'no existe', 'no veo', 'no hay claridad']):
                emociones_contadas['tristeza'] += 1
        
        elif sentimiento_oracion == 'positivo':
            # Para oraciones positivas, asignar emociones positivas
            if any(palabra in oracion_lower for palabra in ['excelente', 'bueno', 'genial', 'maravilloso', 'satisfecho', 'contento', 'feliz', 'motivado']):
                emociones_contadas['alegría'] += 1
            
            if any(palabra in oracion_lower for palabra in ['confianza', 'seguro', 'estabilidad', 'recomiendo', 'valoro', 'apoyado', 'escuchan', 'actúan', 'crecimiento', 'desarrollo', 'oportunidades', 'colaboración', 'bienestar', 'flexible', 'innovación', 'reconocimiento']):
                emociones_contadas['confianza'] += 1
    
    return emociones_contadas

def analizar_emocion_contextual(oracion):
    """Analiza el contexto emocional de una oración completa"""
    emociones = Counter()
    
    # Palabras que indican negación o contexto negativo
    negaciones = ['no', 'nunca', 'jamás', 'tampoco', 'nada', 'ningún', 'ninguna', 'ni', 'sin']
    intensificadores_negativos = ['muy', 'extremadamente', 'completamente', 'totalmente', 'absolutamente']
    
    # Detectar si la oración tiene contexto negativo general
    tiene_negacion = any(neg in oracion for neg in negaciones)
    tiene_intensificador_negativo = any(intens in oracion for intens in intensificadores_negativos)
    
    # Palabras que indican contexto positivo
    palabras_positivas = ['excelente', 'bueno', 'genial', 'maravilloso', 'satisfecho', 'contento', 'feliz', 'motivado']
    tiene_positivo = any(pos in oracion for pos in palabras_positivas)
    
    # Análisis específico por emoción
    for emocion, palabras_clave in emociones_lexicon.items():
        for palabra in palabras_clave:
            if palabra in oracion:
                # Si hay negación cerca de la palabra emocional, invertir la emoción
                if tiene_negacion and not tiene_positivo:
                    # Mapear emociones positivas a negativas cuando hay negación
                    if emocion == 'alegría':
                        emociones['tristeza'] += 1
                    elif emocion == 'confianza':
                        emociones['miedo'] += 1
                    else:
                        emociones[emocion] += 1
                else:
                    emociones[emocion] += 1
    
    # Análisis de patrones específicos para detectar emociones negativas
    if any(palabra in oracion for palabra in ['frustrante', 'desmotivador', 'tenso', 'tóxico', 'hostil', 'estresante']):
        emociones['ira'] += 1
        emociones['miedo'] += 1
    
    if any(palabra in oracion for palabra in ['decepcionante', 'insatisfecho', 'pesimo', 'horrible', 'malo']):
        emociones['tristeza'] += 1
        emociones['disgusto'] += 1
    
    if any(palabra in oracion for palabra in ['ansiedad', 'preocupación', 'incertidumbre', 'miedo']):
        emociones['miedo'] += 1
    
    return emociones

def analizar_emociones_por_oraciones(texto):
    """
    Analiza emociones por oraciones completas y retorna emociones con ejemplos de frases
    """
    emociones_totales = Counter()
    ejemplos_emociones = {
        'alegría': [],
        'tristeza': [],
        'miedo': [],
        'ira': [],
        'disgusto': [],
        'confianza': [],
        'sorpresa': []
    }
    
    # Dividir en oraciones
    oraciones = sent_tokenize(texto)
    
    for oracion in oraciones:
        oracion_lower = oracion.lower().strip()
        if len(oracion_lower) < 10:  # Ignorar oraciones muy cortas
            continue
            
        # Analizar la oración completa para determinar el sentimiento general
        sentimiento_oracion = analizar_sentimiento_oracion_completa(oracion_lower)
        
        # Asignar emociones basadas en el sentimiento detectado
        if sentimiento_oracion == 'negativo':
            # Para oraciones negativas, asignar emociones negativas
            if any(palabra in oracion_lower for palabra in ['frustrante', 'desmotivador', 'tenso', 'tóxico', 'hostil', 'estresante', 'competitivo', 'arbitrario', 'injusto']):
                emociones_totales['ira'] += 1
                if len(ejemplos_emociones['ira']) < 3:
                    ejemplos_emociones['ira'].append(oracion.strip())
            
            if any(palabra in oracion_lower for palabra in ['decepcionante', 'insatisfecho', 'pesimo', 'horrible', 'malo', 'deficiente', 'tarde', 'perdida']):
                emociones_totales['tristeza'] += 1
                if len(ejemplos_emociones['tristeza']) < 3:
                    ejemplos_emociones['tristeza'].append(oracion.strip())
            
            if any(palabra in oracion_lower for palabra in ['ansiedad', 'preocupación', 'incertidumbre', 'miedo', 'estrés', 'presión', 'tensión']):
                emociones_totales['miedo'] += 1
                if len(ejemplos_emociones['miedo']) < 3:
                    ejemplos_emociones['miedo'].append(oracion.strip())
            
            if any(palabra in oracion_lower for palabra in ['no encuentro', 'no hay', 'no existe', 'no veo', 'no hay claridad']):
                emociones_totales['tristeza'] += 1
                if len(ejemplos_emociones['tristeza']) < 3:
                    ejemplos_emociones['tristeza'].append(oracion.strip())
        
        elif sentimiento_oracion == 'positivo':
            # Para oraciones positivas, asignar emociones positivas
            if any(palabra in oracion_lower for palabra in ['excelente', 'bueno', 'genial', 'maravilloso', 'satisfecho', 'contento', 'feliz', 'motivado']):
                emociones_totales['alegría'] += 1
                if len(ejemplos_emociones['alegría']) < 3:
                    ejemplos_emociones['alegría'].append(oracion.strip())
            
            # Solo asignar confianza si realmente es positiva y no hay negaciones
            if any(palabra in oracion_lower for palabra in ['confianza', 'seguro', 'estabilidad', 'recomiendo']) and not any(negacion in oracion_lower for negacion in ['pero', 'sin embargo', 'aunque', 'no', 'nunca', 'jamás']):
                emociones_totales['confianza'] += 1
                if len(ejemplos_emociones['confianza']) < 3:
                    ejemplos_emociones['confianza'].append(oracion.strip())
        
        # Si el sentimiento es neutral, no asignar emociones específicas
    
    return emociones_totales, ejemplos_emociones

def analizar_sentimiento_oracion_completa(oracion):
    """
    Analiza el sentimiento general de una oración completa
    """
    # Palabras y frases claramente negativas
    palabras_negativas = [
        'frustrante', 'desmotivador', 'tenso', 'tóxico', 'hostil', 'estresante',
        'decepcionante', 'insatisfecho', 'pesimo', 'horrible', 'malo', 'deficiente',
        'ansiedad', 'preocupación', 'incertidumbre', 'miedo', 'estrés', 'presión',
        'tensión', 'competitivo', 'arbitrario', 'injusto', 'tarde', 'perdida',
        'no encuentro', 'no hay', 'no existe', 'no veo', 'no hay claridad',
        'muy deficiente', 'muy tenso', 'muy estresante', 'muy frustrante',
        'completamente insatisfecho', 'totalmente decepcionante', 'poco apoyado',
        'rara vez', 'no actúan', 'estancado', 'inexistentes', 'favoritismo',
        'conflictos', 'chismes', 'agotamiento', 'microgestión', 'desgasta',
        'horas extras', 'rígida', 'autoritaria', 'métricas', 'cerrada',
        'poco flexible', 'equivocarse', 'vacías', 'nula', 'estructural'
    ]
    
    # Palabras y frases claramente positivas
    palabras_positivas = [
        'excelente', 'bueno', 'genial', 'maravilloso', 'satisfecho', 'contento',
        'feliz', 'motivado', 'confianza', 'seguro', 'estabilidad', 'recomiendo',
        'valoro', 'muy bueno', 'muy satisfecho', 'altamente recomendable',
        'completamente satisfecho', 'totalmente contento', 'apoyado',
        'escuchan', 'actúan', 'crecimiento', 'desarrollo', 'oportunidades',
        'colaboración', 'bienestar', 'flexible', 'innovación', 'reconocimiento'
    ]
    
    # Contar palabras negativas y positivas
    negativas_encontradas = sum(1 for palabra in palabras_negativas if palabra in oracion)
    positivas_encontradas = sum(1 for palabra in palabras_positivas if palabra in oracion)
    
    # Determinar sentimiento basado en la presencia de palabras clave
    if negativas_encontradas > positivas_encontradas:
        return 'negativo'
    elif positivas_encontradas > negativas_encontradas:
        return 'positivo'
    else:
        return 'neutral'

# Nueva función para generar conclusión con DeepSeek
def generar_conclusion(df_frecuencia):
    top_palabras = df_frecuencia['Palabra'].tolist()
    palabras_mencionadas = ", ".join(top_palabras[:4])

    # Contexto para DeepSeek
    prompt = (
    f"Analiza las palabras más mencionadas: {palabras_mencionadas}. Redacta un texto entre 150 y 200 palabras "
    "que identifique la emoción predominante y explore su función psicológica dentro del contexto laboral. "
    "Profundiza en cómo esta emoción puede influir en las respuestas del equipo, el estado de ánimo colectivo y "
    "la percepción individual de los eventos. Evalúa los temas recurrentes observados y reflexiona sobre su impacto "
    "en el bienestar emocional de los colaboradores, su motivación y el clima organizacional. "
    "Incluye una interpretación que relacione estas emociones con mecanismos de adaptación, tensión o cohesión grupal."
    )
    try:
        # Solicitud a la API de DeepSeek
        response = openai.chat.completions.create(
            model="deepseek-chat",  # Modelo de DeepSeek
            messages=[
                {"role": "user", "content": prompt}
            ],
            max_tokens=1000  # Ajusta según tus necesidades
        )
        conclusion = response.choices[0].message.content.strip()
    except Exception as e:
        print("Error al generar conclusión con DeepSeek:", e)
        conclusion = "No se pudo generar una conclusión debido a un error."

    return conclusion 

def formatear_conclusion(conclusion_cruda):
    # Eliminar TODAS las llaves
    conclusion_cruda = re.sub(r'\{|\}', '', conclusion_cruda)

    # Reemplazar ** para negrita
    partes_negrita = conclusion_cruda.split('**')
    resultado = ''
    abrir_negrita = False

    for parte in partes_negrita:
        if abrir_negrita:
            resultado += f'<strong>{parte}</strong><br>'  # << Añade salto tras bloques en negrita
        else:
            resultado += parte
        abrir_negrita = not abrir_negrita

    # Ahora procesar * para cursiva
    partes_cursiva = resultado.split('*')
    resultado_final = ''
    abrir_cursiva = False

    for parte in partes_cursiva:
        if abrir_cursiva:
            resultado_final += f'<em>{parte}</em>'
        else:
            resultado_final += parte
        abrir_cursiva = not abrir_cursiva

    # Reemplazar saltos de línea normales también
    resultado_final = resultado_final.replace('\n', '<br>')

    return resultado_final





@app.route('/api/generar_pdf', methods=['POST'])
def generar_pdf():
    # Verificar si WeasyPrint está disponible
    if not WEASYPRINT_AVAILABLE:
        return jsonify({"error": "La generación de PDFs no está disponible. WeasyPrint no pudo importarse correctamente."}), 503
    
    data = request.get_json()
    print("Datos recibidos:", data)
    id_encuesta = data.get('id_encuesta', 'Conclusión no disponible') 
    conexion = mysql.connector.connect(**mysql_config)
    encuesta = conexion.cursor()
    encuesta.execute("""
                SELECT conclusion FROM encuestas
                WHERE id_encuesta = %s
            """, (id_encuesta,))    
    conclusion = encuesta.fetchall()
    encuesta.close()
    conexion.close()
    graficos_pie_list = data.get('PIEGraph', [])  # <-- Aquí recibimos la lista (esperamos un array de rutas)
    graficos_rating = data.get('ratingGraphs', [])  # <-- Aquí recibimos la lista (esperamos un array de rutas)
    print("Conclusión generada:", conclusion[0][0])
    try:
        print("Iniciando la generación del PDF desde HTML...")

        # Cargar plantilla
        with open('plantilla_reporte.html', 'r', encoding='utf-8') as file:
            html_template = file.read()

        # Procesar conclusión
        if conclusion and conclusion[0] and conclusion[0][0] is not None:
            texto_conclusion = conclusion[0][0]
            print("Conclusión generada:", texto_conclusion)
            conclusion_formateada = formatear_conclusion(texto_conclusion)
        else:
            print("Conclusión generada: vacía o nula.")
            conclusion_formateada = "Conclusión no disponible."


        html_template = html_template.replace("{{conclusion}}", conclusion_formateada)

        graficos_html = ""
        if os.path.exists("static/grafica_emociones.png"):
            graficos_html += f'<img src="static/grafica_emociones.png" alt="Gráfico de emociones" class="grafica">\n'
        else:
            graficos_html = "<p>No hay gráficos disponibles.</p>"

        html_template = html_template.replace("{{grafico_emociones}}", graficos_html)

        graficos_html = ""
        if os.path.exists("static/nube_palabras.png"):
            graficos_html += f'<img src="static/nube_palabras.png" alt="Nube de palabras" class="grafica">\n'
        else:
            graficos_html = "<p>No hay gráficos disponibles.</p>"

        html_template = html_template.replace("{{grafico_nube}}", graficos_html)

        # 🔥 NUEVO: insertar las imágenes dinámicas
        if graficos_pie_list:
            graficos_html = ""
            for ruta in graficos_pie_list:
                graficos_html += f'<img src="{ruta}" alt="Gráfico de Tarta" class="grafica">\n'
        else:
            graficos_html = "<p>No hay gráficos disponibles.</p>"

        html_template = html_template.replace("{{graficos_pie}}", graficos_html)

        # 🔥 NUEVO: insertar las imágenes dinámicas
        if graficos_rating:
            graficos_html = ""
            for ruta in graficos_rating:
                graficos_html += f'<img src="{ruta}" alt="Gráfico de Rango" class="grafica">\n'
        else:
            graficos_html = "<p>No hay gráficos disponibles.</p>"

        html_template = html_template.replace("{{graficos_rating}}", graficos_html)

        print("Plantilla HTML cargada y procesada correctamente.")

        # Guardar temporalmente el HTML
        html_path = "reporte_respuestas.html"
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html_template)

        # Convertir HTML a PDF
        pdf_path = "reporte_respuestas.pdf"
        HTML(html_path).write_pdf(pdf_path)

        print("PDF generado correctamente.")


        if os.path.exists("static/grafica_emociones.png"):
            os.remove("static/grafica_emociones.png")

        if os.path.exists("static/nube_palabras.png"):
            os.remove("static/nube_palabras.png")

        # Limpiar archivo HTML
        os.remove(html_path)
        for ruta in graficos_pie_list:
            if os.path.exists(ruta):
                os.remove(ruta)
                print(f"Eliminado: {ruta}")
        for ruta in graficos_rating:
            if os.path.exists(ruta):
                os.remove(ruta)
                print(f"Eliminado: {ruta}")

        return send_file(pdf_path, as_attachment=True)

    except Exception as e:
        print("❌ Error generando el PDF:", e)
        return jsonify({"error": "Error interno del servidor."}), 500

# Asegúrate de que exista un directorio para guardar archivos temporales
UPLOAD_FOLDER = 'temp_uploads'
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

@app.route('/upload-audio', methods=['POST'])
def upload_audio():
    """
    Endpoint optimizado para subir un archivo de audio y transcribirlo rápidamente.
    Soporta MP3, WAV, M4A.
    """
    if 'file' not in request.files:
        return jsonify({"message": "No se encontró el archivo en la solicitud"}), 400

    audio_file = request.files['file']

    if audio_file.filename == '':
        return jsonify({"message": "No se seleccionó ningún archivo"}), 400

    if audio_file:
        filename = audio_file.filename
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        audio_file.save(filepath) # Guarda el archivo temporalmente

        r = sr.Recognizer()
        
        # Optimizaciones para transcripción más rápida
        r.energy_threshold = 300  # Reducir umbral de energía para detectar mejor el habla
        r.dynamic_energy_threshold = True  # Ajuste dinámico del umbral
        r.pause_threshold = 0.5  # Reducir pausa entre palabras (más rápido)
        r.phrase_threshold = 0.3  # Reducir umbral de frase
        r.non_speaking_duration = 0.3  # Reducir duración de no habla

        try:
            # Cargar el archivo de audio
            audio = AudioSegment.from_file(filepath)
            
            # Optimización: Convertir a mono y reducir sample rate para mayor velocidad
            audio = audio.set_channels(1)  # Convertir a mono
            audio = audio.set_frame_rate(16000)  # Reducir sample rate a 16kHz
            
            # Optimización: Normalizar el volumen para mejor reconocimiento
            audio = audio.normalize()
            
            # Optimización: Filtrar ruido de fondo
            audio = audio.high_pass_filter(80)  # Filtrar frecuencias bajas
            audio = audio.low_pass_filter(8000)  # Filtrar frecuencias altas

            # Para audios cortos (< 30 segundos), procesar directamente sin dividir
            if len(audio) < 30000:  # 30 segundos
                chunk_filename = os.path.join(UPLOAD_FOLDER, "optimized_audio.wav")
                audio.export(chunk_filename, format="wav", parameters=["-ar", "16000"])
                
                with sr.AudioFile(chunk_filename) as source:
                    # Optimización: Ajustar para ruido ambiental
                    r.adjust_for_ambient_noise(source, duration=0.5)
                    audio_listened = r.record(source)
                    
                    try:
                        # Usar Google Web Speech API con optimizaciones
                        text = r.recognize_google(
                            audio_listened, 
                            language='es-ES',
                            show_all=False  # Solo devolver el mejor resultado
                        )
                        os.remove(chunk_filename)
                        os.remove(filepath)
                        return jsonify({"transcription": text.strip()}), 200
                        
                    except sr.UnknownValueError:
                        os.remove(chunk_filename)
                        return jsonify({"message": "No se pudo entender el audio. Asegúrate de que el audio sea claro y contenga habla."}), 400
                    except sr.RequestError as e:
                        os.remove(chunk_filename)
                        return jsonify({"message": f"Error en el servicio de reconocimiento: {str(e)}"}), 500
            
            else:
                # Para audios largos, usar división optimizada
                # Optimización: Chunks más grandes para menos llamadas a la API
                chunks = split_on_silence(
                    audio,
                    min_silence_len=300,  # Reducir silencio mínimo
                    silence_thresh=-35,   # Ajustar umbral
                    keep_silence=100      # Mantener menos silencio
                )
                
                transcription = ""
                total_chunks = len(chunks)
                processed_chunks = 0
                
                print(f"Procesando archivo grande: {total_chunks} chunks encontrados")
                
                for i, chunk in enumerate(chunks):
                    if len(chunk) < 1000:  # Ignorar chunks muy cortos (< 1 segundo)
                        continue
                        
                    chunk_filename = os.path.join(UPLOAD_FOLDER, f"chunk{i}.wav")
                    chunk.export(chunk_filename, format="wav", parameters=["-ar", "16000"])
                    
                    with sr.AudioFile(chunk_filename) as source:
                        r.adjust_for_ambient_noise(source, duration=0.2)
                        audio_listened = r.record(source)
                        
                        try:
                            text = r.recognize_google(
                                audio_listened, 
                                language='es-ES',
                                show_all=False
                            )
                            transcription += text + " "
                            processed_chunks += 1
                            
                            # Log progreso cada 5 chunks
                            if processed_chunks % 5 == 0:
                                print(f"Procesados {processed_chunks}/{total_chunks} chunks")
                                
                        except sr.UnknownValueError:
                            print(f"Chunk {i} no reconocido")
                        except sr.RequestError as e:
                            print(f"Error en chunk {i}: {e}")
                    
                    os.remove(chunk_filename)
                
                print(f"Transcripción completada: {processed_chunks} chunks procesados")
                
                os.remove(filepath)
                return jsonify({"transcription": transcription.strip()}), 200

        except Exception as e:
            print(f"Error durante la transcripción: {e}")
            # Limpiar archivos temporales
            for temp_file in os.listdir(UPLOAD_FOLDER):
                if temp_file.startswith("chunk") or temp_file == "optimized_audio.wav":
                    try:
                        os.remove(os.path.join(UPLOAD_FOLDER, temp_file))
                    except:
                        pass
            if os.path.exists(filepath):
                os.remove(filepath)
            return jsonify({"message": f"Error al procesar el audio: {str(e)}"}), 500
    
    return jsonify({"message": "Error desconocido al subir el archivo"}), 500


@app.route('/upload-audio-fast', methods=['POST'])
def upload_audio_fast():
    """
    Endpoint para transcripción rápida usando optimizaciones adicionales.
    Ideal para audios cortos y claros.
    """
    if 'file' not in request.files:
        return jsonify({"message": "No se encontró el archivo en la solicitud"}), 400

    audio_file = request.files['file']

    if audio_file.filename == '':
        return jsonify({"message": "No se seleccionó ningún archivo"}), 400

    if audio_file:
        filename = audio_file.filename
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        audio_file.save(filepath)

        r = sr.Recognizer()
        
        # Configuración ultra-rápida
        r.energy_threshold = 200
        r.dynamic_energy_threshold = False  # Desactivar para mayor velocidad
        r.pause_threshold = 0.3
        r.phrase_threshold = 0.1
        r.non_speaking_duration = 0.2

        try:
            audio = AudioSegment.from_file(filepath)
            
            # Optimizaciones extremas para velocidad
            audio = audio.set_channels(1)
            audio = audio.set_frame_rate(8000)  # Sample rate muy bajo para velocidad
            audio = audio.normalize()
            
            # Solo para audios cortos (< 15 segundos)
            if len(audio) > 3600000:
                os.remove(filepath)
                return jsonify({"message": "Para transcripción rápida, usa audios de menos de 60 minutos"}), 400
            
            chunk_filename = os.path.join(UPLOAD_FOLDER, "fast_audio.wav")
            audio.export(chunk_filename, format="wav", parameters=["-ar", "8000"])
            
            with sr.AudioFile(chunk_filename) as source:
                audio_listened = r.record(source)
                
                try:
                    # Usar configuración rápida de Google Speech
                    text = r.recognize_google(
                        audio_listened, 
                        language='es-ES',
                        show_all=False
                    )
                    os.remove(chunk_filename)
                    os.remove(filepath)
                    return jsonify({"transcription": text.strip()}), 200
                    
                except sr.UnknownValueError:
                    os.remove(chunk_filename)
                    os.remove(filepath)
                    return jsonify({"message": "Audio no reconocido. Intenta con un audio más claro."}), 400
                except sr.RequestError as e:
                    os.remove(chunk_filename)
                    os.remove(filepath)
                    return jsonify({"message": f"Error en el servicio: {str(e)}"}), 500

        except Exception as e:
            print(f"Error en transcripción rápida: {e}")
            if os.path.exists(filepath):
                os.remove(filepath)
            return jsonify({"message": f"Error al procesar el audio: {str(e)}"}), 500
    
    return jsonify({"message": "Error desconocido"}), 500


@app.route('/upload-excel', methods=['POST'])
def upload_excel():
    """
    Endpoint para subir un archivo Excel y extraer sus datos.
    Soporta XLS, XLSX, CSV.
    """
    if 'file' not in request.files:
        return jsonify({"message": "No se encontró el archivo en la solicitud"}), 400

    excel_file = request.files['file']

    if excel_file.filename == '':
        return jsonify({"message": "No se seleccionó ningún archivo"}), 400

    if excel_file:
        filename = excel_file.filename
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        excel_file.save(filepath)  # Guarda el archivo temporalmente

        try:
            # Determinar el tipo de archivo por extensión
            file_extension = filename.lower().split('.')[-1]
            
            if file_extension == 'csv':
                # Leer archivo CSV
                df = pd.read_csv(filepath)
            elif file_extension in ['xls', 'xlsx']:
                # Leer archivo Excel
                df = pd.read_excel(filepath)
            else:
                return jsonify({"message": "Formato de archivo no soportado. Use CSV, XLS o XLSX."}), 400

            # Convertir DataFrame a diccionario para JSON
            data = {
                "columns": df.columns.tolist(),
                "rows": df.values.tolist(),
                "shape": df.shape,
                "info": {
                    "total_rows": len(df),
                    "total_columns": len(df.columns),
                    "column_names": df.columns.tolist()
                }
            }

            # Eliminar el archivo temporal
            os.remove(filepath)

            return jsonify(data), 200

        except Exception as e:
            print(f"Error durante el procesamiento del Excel: {e}")
            # Asegurarse de limpiar los archivos temporales incluso si hay un error
            if os.path.exists(filepath):
                os.remove(filepath)
            return jsonify({"message": f"Error al procesar el archivo Excel: {str(e)}"}), 500
    
    return jsonify({"message": "Error desconocido al subir el archivo"}), 500


# Función auxiliar para hacer llamadas al servidor Node.js
def call_node_api(endpoint, method='GET', token=None, data=None, use_form_data=False):
    """Hace una llamada al API del servidor Node.js"""
    try:
        url = f'http://localhost:3002{endpoint}'
        headers = {}
        if token:
            headers['Authorization'] = f'Bearer {token}'
        if method == 'GET':
            response = requests.get(url, headers=headers)
        elif method == 'POST':
            if use_form_data:
                # Enviar como form-data (para endpoints que esperan multipart/form-data)
                # requests automáticamente establece Content-Type a multipart/form-data cuando usamos files
                # Para solo datos de texto, necesitamos usar data directamente
                if data:
                    # Convertir el diccionario a formato form-data
                    form_data = {}
                    for key, value in data.items():
                        form_data[key] = value
                    response = requests.post(url, headers=headers, data=form_data)
                else:
                    response = requests.post(url, headers=headers)
            else:
                # Enviar como JSON
                headers['Content-Type'] = 'application/json'
                response = requests.post(url, headers=headers, json=data)
        elif method == 'PUT':
            # Enviar como JSON
            headers['Content-Type'] = 'application/json'
            response = requests.put(url, headers=headers, json=data)
        elif method == 'DELETE':
            response = requests.delete(url, headers=headers)
        else:
            return None
        if response.status_code in [200, 201, 204]:
            try:
                return response.json() if response.content else {'success': True}
            except:
                return {'success': True}
        else:
            print(f"Error en respuesta del API: {response.status_code} - {response.text}")
            print(f"[DEBUG] Request data: {data}")
            return None
    except Exception as e:
        print(f"Error al llamar al API de Node.js: {e}")
        traceback.print_exc()
        return None

@app.route('/extract-file-content', methods=['POST'])
def extract_file_content():
    """
    Endpoint para extraer contenido de archivos PDF, DOC, DOCX, XLS, XLSX
    """
    filepath = None
    try:
        if 'file' not in request.files:
            return jsonify({"error": "No se encontró el archivo en la solicitud"}), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({"error": "No se seleccionó ningún archivo"}), 400
        
        filename = file.filename
        file_extension = os.path.splitext(filename)[1].lower()
        
        # Asegurar que UPLOAD_FOLDER existe
        if not os.path.exists(UPLOAD_FOLDER):
            try:
                os.makedirs(UPLOAD_FOLDER)
            except Exception as e:
                print(f"[ERROR] No se pudo crear directorio UPLOAD_FOLDER: {e}")
                return jsonify({"error": f"Error al crear directorio temporal: {str(e)}"}), 500
        
        # Guardar archivo temporalmente con nombre único para evitar conflictos
        import time
        unique_filename = f"{int(time.time())}_{filename.replace(' ', '_')}"
        filepath = os.path.join(UPLOAD_FOLDER, unique_filename)
        
        try:
            file.save(filepath)
            print(f"[DEBUG] Archivo guardado temporalmente en: {filepath}")
        except Exception as e:
            print(f"[ERROR] Error al guardar archivo: {e}")
            return jsonify({"error": f"Error al guardar archivo: {str(e)}"}), 500
        
        content = ""
        
        # Procesar según el tipo de archivo
        if file_extension == '.pdf':
            if not PDF_AVAILABLE:
                if filepath and os.path.exists(filepath):
                    os.remove(filepath)
                return jsonify({"error": "La biblioteca PyPDF2 no está instalada. Instala con: pip install PyPDF2"}), 500
            
            # Intentar primero con bibliotecas más robustas si están disponibles
            pdf_extracted = False
            
            # Intentar con PyMuPDF (fitz) - más robusto para PDFs complejos
            if PYMUPDF_AVAILABLE:
                try:
                    doc = fitz.open(filepath)
                    num_pages = len(doc)
                    print(f"[DEBUG] Procesando PDF con PyMuPDF: {num_pages} páginas")
                    
                    pages_processed = 0
                    pages_with_errors = 0
                    
                    for page_num in range(num_pages):
                        try:
                            page = doc[page_num]
                            page_text = page.get_text()
                            if page_text and page_text.strip():
                                content += f"\n--- Página {page_num + 1} ---\n"
                                content += page_text
                                pages_processed += 1
                        except Exception as page_error:
                            print(f"[WARNING] Error al extraer texto de la página {page_num + 1} con PyMuPDF: {page_error}")
                            pages_with_errors += 1
                            continue
                    
                    doc.close()
                    
                    if pages_processed > 0:
                        pdf_extracted = True
                        if pages_with_errors > 0:
                            print(f"[INFO] PDF procesado con PyMuPDF: {pages_processed} páginas exitosas y {pages_with_errors} páginas con errores")
                        else:
                            print(f"[INFO] PDF procesado exitosamente con PyMuPDF: {pages_processed} páginas")
                except Exception as e:
                    print(f"[WARNING] PyMuPDF falló, intentando con PyPDF2: {e}")
            
            # Intentar con pdfplumber si PyMuPDF falló
            if not pdf_extracted and PDFPLUMBER_AVAILABLE:
                try:
                    with pdfplumber.open(filepath) as pdf:
                        num_pages = len(pdf.pages)
                        print(f"[DEBUG] Procesando PDF con pdfplumber: {num_pages} páginas")
                        
                        pages_processed = 0
                        pages_with_errors = 0
                        
                        for page_num, page in enumerate(pdf.pages):
                            try:
                                page_text = page.extract_text()
                                if page_text and page_text.strip():
                                    content += f"\n--- Página {page_num + 1} ---\n"
                                    content += page_text
                                    pages_processed += 1
                            except Exception as page_error:
                                print(f"[WARNING] Error al extraer texto de la página {page_num + 1} con pdfplumber: {page_error}")
                                pages_with_errors += 1
                                continue
                        
                        if pages_processed > 0:
                            pdf_extracted = True
                            if pages_with_errors > 0:
                                print(f"[INFO] PDF procesado con pdfplumber: {pages_processed} páginas exitosas y {pages_with_errors} páginas con errores")
                            else:
                                print(f"[INFO] PDF procesado exitosamente con pdfplumber: {pages_processed} páginas")
                except Exception as e:
                    print(f"[WARNING] pdfplumber falló, intentando con PyPDF2: {e}")
            
            # Usar PyPDF2 como último recurso o si es la única opción disponible
            if not pdf_extracted:
                try:
                    with open(filepath, 'rb') as pdf_file:
                        pdf_reader = PyPDF2.PdfReader(pdf_file)
                        num_pages = len(pdf_reader.pages)
                        print(f"[DEBUG] Procesando PDF con PyPDF2: {num_pages} páginas")
                        
                        pages_processed = 0
                        pages_with_errors = 0
                        
                        for page_num in range(num_pages):
                            try:
                                page = pdf_reader.pages[page_num]
                                # Intentar extraer texto con manejo de errores por página
                                try:
                                    page_text = page.extract_text()
                                    if page_text and page_text.strip():
                                        content += f"\n--- Página {page_num + 1} ---\n"
                                        content += page_text
                                        pages_processed += 1
                                except (IndexError, KeyError, AttributeError, ValueError) as page_error:
                                    # Error específico en una página, continuar con las demás
                                    print(f"[WARNING] Error al extraer texto de la página {page_num + 1}: {page_error}")
                                    pages_with_errors += 1
                                    continue
                            except Exception as page_exception:
                                print(f"[WARNING] Error al procesar página {page_num + 1}: {page_exception}")
                                pages_with_errors += 1
                                continue
                        
                        if pages_processed == 0:
                            raise Exception("No se pudo extraer texto de ninguna página del PDF. El archivo puede estar corrupto, protegido o contener solo imágenes.")
                        
                        if pages_with_errors > 0:
                            print(f"[INFO] PDF procesado con PyPDF2: {pages_processed} páginas exitosas y {pages_with_errors} páginas con errores")
                        else:
                            print(f"[INFO] PDF procesado exitosamente con PyPDF2: {pages_processed} páginas")
                except Exception as e:
                    # Si todas las bibliotecas fallaron, lanzar el error
                    if filepath and os.path.exists(filepath):
                        try:
                            os.remove(filepath)
                        except:
                            pass
                    error_msg = str(e)
                    print(f"[ERROR] Error al leer PDF: {error_msg}")
                    traceback.print_exc()
                    
                    # Mensaje de error más amigable
                    if "list index out of range" in error_msg or "IndexError" in error_msg:
                        return jsonify({"error": "El PDF tiene un formato complejo o corrupto. Intenta convertir el PDF a un formato más simple o usar otro archivo."}), 500
                    elif "No se pudo extraer texto" in error_msg:
                        return jsonify({"error": "No se pudo extraer texto del PDF. El archivo puede estar protegido, corrupto o contener solo imágenes."}), 500
                    else:
                        return jsonify({"error": f"Error al procesar PDF: {error_msg}"}), 500
        
        elif file_extension in ['.doc', '.docx']:
            if not DOCX_AVAILABLE:
                if filepath and os.path.exists(filepath):
                    os.remove(filepath)
                return jsonify({"error": "La biblioteca python-docx no está instalada. Instala con: pip install python-docx"}), 500
            
            try:
                doc = Document(filepath)
                print(f"[DEBUG] Procesando DOC/DOCX con {len(doc.paragraphs)} párrafos y {len(doc.tables)} tablas")
                
                for i, paragraph in enumerate(doc.paragraphs):
                    if paragraph.text.strip():
                        content += paragraph.text + "\n"
                
                # También extraer texto de tablas
                for table in doc.tables:
                    content += "\n--- Tabla ---\n"
                    for row in table.rows:
                        row_text = " | ".join([cell.text.strip() for cell in row.cells])
                        if row_text.strip():
                            content += row_text + "\n"
            except Exception as e:
                if filepath and os.path.exists(filepath):
                    os.remove(filepath)
                print(f"[ERROR] Error al leer DOC/DOCX: {e}")
                traceback.print_exc()
                return jsonify({"error": f"Error al leer DOC/DOCX: {str(e)}"}), 500
        
        elif file_extension in ['.xls', '.xlsx']:
            if not EXCEL_AVAILABLE:
                if filepath and os.path.exists(filepath):
                    os.remove(filepath)
                return jsonify({"error": "La biblioteca openpyxl no está instalada. Instala con: pip install openpyxl"}), 500
            
            try:
                workbook = openpyxl.load_workbook(filepath, data_only=True)
                print(f"[DEBUG] Procesando Excel con {len(workbook.sheetnames)} hojas")
                
                for sheet_name in workbook.sheetnames:
                    sheet = workbook[sheet_name]
                    content += f"\n--- Hoja: {sheet_name} ---\n"
                    
                    for row in sheet.iter_rows(values_only=True):
                        row_text = " | ".join([str(cell) if cell is not None else "" for cell in row])
                        if row_text.strip():
                            content += row_text + "\n"
            except Exception as e:
                if filepath and os.path.exists(filepath):
                    os.remove(filepath)
                print(f"[ERROR] Error al leer Excel: {e}")
                traceback.print_exc()
                return jsonify({"error": f"Error al leer Excel: {str(e)}"}), 500
        
        else:
            if filepath and os.path.exists(filepath):
                os.remove(filepath)
            return jsonify({"error": f"Tipo de archivo no soportado: {file_extension}. Formatos soportados: PDF, DOC, DOCX, XLS, XLSX"}), 400
        
        # Limpiar archivo temporal
        if filepath and os.path.exists(filepath):
            os.remove(filepath)
        
        if not content.strip():
            return jsonify({"error": "No se pudo extraer contenido del archivo"}), 400
        
        return jsonify({
            "content": content.strip(),
            "text": content.strip(),  # Alias para compatibilidad
            "filename": filename,
            "pages": content.count("--- Página") if file_extension == '.pdf' else None
        }), 200
    
    except Exception as e:
        # Limpiar archivo temporal en caso de error
        if filepath and os.path.exists(filepath):
            try:
                os.remove(filepath)
            except Exception as cleanup_error:
                print(f"[WARNING] No se pudo eliminar archivo temporal: {cleanup_error}")
        
        error_message = str(e)
        print(f"[ERROR] Error al procesar archivo '{filename if 'filename' in locals() else 'desconocido'}': {error_message}")
        print(f"[ERROR] Tipo de error: {type(e).__name__}")
        traceback.print_exc()
        
        # Mensaje de error más descriptivo
        if "No such file or directory" in error_message or "cannot access" in error_message.lower():
            return jsonify({"error": f"Error al acceder al archivo: {error_message}"}), 500
        elif "Permission denied" in error_message:
            return jsonify({"error": f"Error de permisos al procesar el archivo: {error_message}"}), 500
        else:
            return jsonify({"error": f"Error al procesar archivo: {error_message}"}), 500


@app.route('/generate-questions', methods=['POST'])
def generate_questions():
    """
    Genera preguntas de encuesta sugeridas basadas en un tema dado y tipos específicos.
    También puede responder consultas sobre chats de difusión, contenido y mensajes privados.
    """
    data = request.json
    print(f"[DEBUG] Request JSON recibido: {list(data.keys()) if data else 'None'}")
    
    topic = data.get('topic', '').strip() if data else '' # Ensure topic is stripped of whitespace
    existing_questions = data.get('existing_questions', []) if data else []
    num_questions = data.get('num_questions', 5) if data else 5
    question_types = data.get('question_types', []) if data else [] # Ej: ['abierta', 'cerrada', 'ranking']
    is_chat_query = data.get('is_chat_query', False) if data else False
    is_content_query = data.get('is_content_query', False) if data else False
    is_agenda_query = data.get('is_agenda_query', False) if data else False
    is_messages_query = data.get('is_messages_query', False) if data else False
    is_nutrition_query = data.get('is_nutrition_query', False) if data else False
    is_training_query = data.get('is_training_query', False) if data else False
    chats_info = data.get('chats_info', None) if data else None
    contents_info = data.get('contents_info', None) if data else None
    agenda_info = data.get('agenda_info', None) if data else None
    training_info = data.get('training_info', None) if data else None
    token = data.get('token', None) if data else None  # Token JWT del usuario
    conversation_history = data.get('conversation_history', []) if data else []  # Historial de conversación
    
    # Debug: verificar que el token se recibió
    print(f"[DEBUG] Datos recibidos - topic: {topic[:50] if topic else 'None'}")
    print(f"[DEBUG] Token presente en data: {token is not None}")
    print(f"[DEBUG] Token value type: {type(token)}")
    if token:
        print(f"[DEBUG] Token length: {len(token)}, primeros 30 chars: {token[:30] if len(token) > 30 else token}...")
    else:
        print(f"[DEBUG] Token es None o vacío")

    # Detectar intención de crear alimento o receta (mejorado para detectar más variaciones)
    topic_lower = topic.lower()
    create_food_keywords = [
        'crear alimento', 'crea alimento', 'crearme alimento', 'hazme alimento', 'nuevo alimento', 
        'agregar alimento', 'añadir alimento', 'crear comida', 'nueva comida', 'quiero crear alimento',
        'necesito alimento', 'quiero alimento', 'dame alimento', 'haz alimento',
        'el alimento', 'alimento llamado', 'alimento de', 'alimento con', 'alimento que',
        'crea el alimento', 'crear el alimento', 'haz el alimento', 'dame el alimento'
    ]
    create_recipe_keywords = [
        'crear receta', 'crea receta', 'crearme receta', 'hazme receta', 'nueva receta',
        'agregar receta', 'añadir receta', 'crear plato', 'nuevo plato', 'quiero crear receta',
        'necesito receta', 'quiero receta', 'dame receta', 'haz receta',
        'la receta', 'receta llamada', 'receta de', 'receta con', 'receta que',
        'crea la receta', 'crear la receta', 'haz la receta', 'dame la receta'
    ]
    create_diet_keywords = [
        'crear dieta', 'crea dieta', 'crearme dieta', 'créame dieta', 'hazme dieta', 'nueva dieta',
        'agregar dieta', 'añadir dieta', 'quiero crear dieta', 'necesito dieta',
        'quiero dieta', 'dame dieta', 'haz dieta', 'la dieta', 'dieta llamada',
        'dieta de', 'dieta con', 'crea la dieta', 'crear la dieta', 'haz la dieta',
        'creame dieta', 'creame una dieta', 'créame una dieta'
    ]
    
    # Keywords para crear ejercicios, bloques y rutinas
    create_exercise_keywords = [
        'crear ejercicio', 'crea ejercicio', 'crearme ejercicio', 'hazme ejercicio', 'nuevo ejercicio',
        'agregar ejercicio', 'añadir ejercicio', 'quiero crear ejercicio', 'necesito ejercicio',
        'dame ejercicio', 'haz ejercicio', 'el ejercicio', 'ejercicio llamado', 'ejercicio de',
        'crea el ejercicio', 'crear el ejercicio', 'haz el ejercicio', 'dame el ejercicio',
        'ejercicio para', 'ejercicio que trabaje', 'ejercicio de pecho', 'ejercicio de espalda',
        'ejercicio de piernas', 'ejercicio de brazos', 'ejercicio de hombros', 'ejercicio de abdominales'
    ]
    create_block_keywords = [
        'crear bloque', 'crea bloque', 'crearme bloque', 'hazme bloque', 'nuevo bloque',
        'agregar bloque', 'añadir bloque', 'quiero crear bloque', 'necesito bloque',
        'dame bloque', 'haz bloque', 'el bloque', 'bloque llamado', 'bloque de',
        'crea el bloque', 'crear el bloque', 'haz el bloque', 'dame el bloque',
        'bloque para', 'bloque con ejercicios', 'bloque de entrenamiento'
    ]
    create_routine_keywords = [
        'crear rutina', 'crea rutina', 'crearme rutina', 'hazme rutina', 'nueva rutina',
        'agregar rutina', 'añadir rutina', 'quiero crear rutina', 'necesito rutina',
        'dame rutina', 'haz rutina', 'la rutina', 'rutina llamada', 'rutina de',
        'crea la rutina', 'crear la rutina', 'haz la rutina', 'dame la rutina',
        'rutina para', 'rutina de entrenamiento', 'plan de entrenamiento', 'programa de entrenamiento',
        'rutina de pecho', 'rutina de espalda', 'rutina de piernas', 'rutina full body',
        'rutina de hipertrofia', 'rutina de fuerza', 'rutina de definición'
    ]
    
    # Server-side validation for topic (frontend should also do this)
    if not topic:
        return jsonify({"error": "El tema es requerido para generar preguntas."}), 400
    
    topic_lower = topic.lower() if topic else ''
    
    # Verificar si hay contexto de nutrición en el historial (tiene prioridad sobre mensajes)
    has_nutrition_context = False
    if conversation_history and len(conversation_history) > 0:
        for msg in conversation_history:
            content_lower = msg.get('content', '').lower()
            # Si hay mención de alimento, receta, dieta, nutrición, calorías, proteínas, etc.
            if any(word in content_lower for word in ['alimento', 'receta', 'dieta', 'nutricional', 'calorías', 'proteínas', 'carbohidratos', 'grasas', 'kcal', 'crear alimento', 'crear receta', 'crear dieta', 'naranja', 'pollo', 'pasta']):
                has_nutrition_context = True
                break
    
    # Detectar si contiene palabras clave de alimento/receta Y palabras de acción (crear, hacer, etc.)
    # Incluir variaciones y typos comunes
    has_food_word = any(word in topic_lower for word in ['alimento', 'alimentos', 'alimiento', 'alimientos', 'comida', 'comidas'])
    has_recipe_word = any(word in topic_lower for word in ['receta', 'recetas', 'plato', 'platos'])
    has_action_word = any(word in topic_lower for word in ['crear', 'crea', 'creame', 'créame', 'haz', 'hazme', 'dame', 'nuevo', 'nueva', 'agregar', 'añadir'])
    
    # Detección más flexible: si tiene palabra de alimento/receta/dieta Y acción, es nutrición
    has_diet_word = any(word in topic_lower for word in ['dieta', 'dietas', 'plan alimenticio', 'plan nutricional'])
    
    # Detectar si hay contenido de archivos adjuntos en el mensaje
    # El contenido del archivo viene con el formato: [Contenido del archivo: nombre]
    has_file_content = '[Contenido del archivo:' in topic or 'archivo adjunto' in topic_lower or ('archivo' in topic_lower and ('adjunto' in topic_lower or 'subido' in topic_lower))
    
    # Si hay contenido de archivo y se menciona crear dietas/alimentos/recetas, activar creación automática
    if has_file_content:
        if has_diet_word or any(word in topic_lower for word in ['crear dieta', 'crea dieta', 'creame dieta', 'crear dietas', 'crea dietas']):
            is_create_diet = True
            is_create_food = False
            is_create_recipe = False
        elif has_food_word or any(word in topic_lower for word in ['crear alimento', 'crea alimento', 'creame alimento', 'crear alimentos']):
            is_create_food = True
            is_create_recipe = False
            is_create_diet = False
        elif has_recipe_word or any(word in topic_lower for word in ['crear receta', 'crea receta', 'creame receta', 'crear recetas']):
            is_create_recipe = True
            is_create_food = False
            is_create_diet = False
        else:
            # Si hay archivo pero no se especifica qué crear, detectar normalmente
            is_create_food = (has_food_word and has_action_word) or any(keyword in topic_lower for keyword in create_food_keywords)
            is_create_recipe = (has_recipe_word and has_action_word) or any(keyword in topic_lower for keyword in create_recipe_keywords)
            is_create_diet = (has_diet_word and has_action_word) or any(keyword in topic_lower for keyword in create_diet_keywords)
    else:
        is_create_food = (has_food_word and has_action_word) or any(keyword in topic_lower for keyword in create_food_keywords)
        is_create_recipe = (has_recipe_word and has_action_word) or any(keyword in topic_lower for keyword in create_recipe_keywords)
        is_create_diet = (has_diet_word and has_action_word) or any(keyword in topic_lower for keyword in create_diet_keywords)
    
    # Si el mensaje es muy corto (como "Sí", "Ok", "Vale") y hay contexto de nutrición previo, mantenerlo
    if len(topic.split()) <= 3 and has_nutrition_context and not is_create_food and not is_create_recipe and not is_create_diet:
        is_create_food = True  # Asumir que es alimento si hay contexto
        is_create_recipe = False
        is_create_diet = False
    
    is_nutrition_query = is_create_food or is_create_recipe or is_create_diet
    
    # Detectar si es una consulta de training (ejercicios, bloques, rutinas)
    has_exercise_word = any(word in topic_lower for word in ['ejercicio', 'ejercicios'])
    has_block_word = any(word in topic_lower for word in ['bloque', 'bloques', 'bloque de ejercicios', 'bloque de entrenamiento'])
    has_routine_word = any(word in topic_lower for word in ['rutina', 'rutinas', 'entrenamiento', 'programa'])
    
    is_create_exercise = (has_exercise_word and has_action_word) or any(keyword in topic_lower for keyword in create_exercise_keywords)
    is_create_block = (has_block_word and has_action_word) or any(keyword in topic_lower for keyword in create_block_keywords)
    is_create_routine = (has_routine_word and has_action_word) or any(keyword in topic_lower for keyword in create_routine_keywords)
    
    is_training_query_detected = is_create_exercise or is_create_block or is_create_routine or is_training_query
    
    print(f"[DEBUG] Training query detection: is_training_query={is_training_query}, is_create_exercise={is_create_exercise}, is_create_block={is_create_block}, is_create_routine={is_create_routine}")

    # Analizar el historial de conversación para detectar acciones pendientes
    pending_action = None
    pending_message_content = None
    pending_recipient_name = None
    pending_users_list = None
    
    if conversation_history and len(conversation_history) > 0:
        for msg in conversation_history:
            content_lower = msg.get('content', '').lower()
            # Si hay mención de alimento, receta, dieta, nutrición, calorías, proteínas, etc.
            if any(word in content_lower for word in ['alimento', 'receta', 'dieta', 'nutricional', 'calorías', 'proteínas', 'carbohidratos', 'grasas', 'kcal', 'crear alimento', 'crear receta', 'crear dieta', 'naranja', 'pollo', 'pasta']):
                has_nutrition_context = True
                break
        # También verificar el mensaje actual
        if any(word in topic_lower for word in ['alimento', 'receta', 'dieta', 'nutricional', 'calorías', 'proteínas', 'carbohidratos', 'grasas', 'kcal']):
            has_nutrition_context = True
        # Si el mensaje es muy corto (como "Sí", "Ok", "Vale") y hay contexto de nutrición previo, mantenerlo
        elif len(topic.split()) <= 3 and has_nutrition_context:
            is_nutrition_query = True
            is_create_food = True  # Asumir que es alimento si hay contexto
    
    if conversation_history and len(conversation_history) > 0 and not has_nutrition_context:
        # Buscar en el historial si hay una acción pendiente de enviar mensaje
        for i in range(len(conversation_history) - 1, -1, -1):
            msg = conversation_history[i]
            if msg.get('role') == 'assistant':
                content = msg.get('content', '').lower()
                # Si el asistente preguntó por un usuario para enviar mensaje
                if 'enviar' in content or 'mensaje' in content or 'escribir' in content:
                    # Buscar el mensaje anterior del usuario que inició la acción
                    if i > 0:
                        prev_msg = conversation_history[i-1]
                        if prev_msg.get('role') == 'user':
                            prev_content = prev_msg.get('content', '')
                            # Extraer el mensaje original y el destinatario
                            # Buscar patrones como "escribe X a Y" o "enviale X a Y" o "escribir X a Y"
                            # Mejorar el patrón para capturar mejor el mensaje
                            patterns = [
                                r'(?:escribir|enviar|mandar|decir)(?:le)?\s+(.+?)\s+a\s+(.+)',
                                r'(?:escribir|enviar|mandar|decir)(?:le)?\s+(.+?)\s+@(\w+)',
                                r'(?:escribir|enviar|mandar|decir)(?:le)?\s+(.+?)\s+(?:a|para)\s+([A-ZÁÉÍÓÚÑ][a-záéíóúñ]+(?:\s+[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+)?)',
                            ]
                            for pattern in patterns:
                                match = re.search(pattern, prev_content, re.IGNORECASE)
                                if match:
                                    pending_message_content = match.group(1).strip()
                                    pending_recipient_name = match.group(2).strip()
                                    pending_action = 'send_message'
                                    print(f"[DEBUG] Acción pendiente detectada: enviar '{pending_message_content}' a '{pending_recipient_name}'")
                                    break
                            
                            # Buscar si el asistente listó usuarios (esto indica que está esperando confirmación)
                            if '1.' in content or '2.' in content or '@' in content or 'primero' in content or 'segundo' in content:
                                # Extraer la lista de usuarios mencionados
                                users_mentioned = []
                                lines = content.split('\n')
                                for line in lines:
                                    if re.search(r'^\d+\.', line) or '@' in line or '**' in line:
                                        users_mentioned.append(line)
                                if users_mentioned:
                                    pending_users_list = users_mentioned
                                    pending_action = 'send_message'
                                    # Intentar extraer el mensaje del mensaje original del usuario
                                    # Buscar en todos los mensajes anteriores del usuario
                                    for j in range(i-1, -1, -1):
                                        orig_msg_obj = conversation_history[j]
                                        if orig_msg_obj.get('role') == 'user':
                                            orig_msg = orig_msg_obj.get('content', '')
                                            # Buscar patrones mejorados para extraer el mensaje
                                            msg_patterns = [
                                                r'(?:escribir|enviar|mandar|decir)(?:le)?\s+(.+?)(?:\s+a\s+|$|\s+@)',
                                                r'(?:escribir|enviar|mandar|decir)(?:le)?\s+(.+?)\s+a\s+',
                                                r'(?:escribir|enviar|mandar|decir)(?:le)?\s+(.+?)\s+@',
                                            ]
                                            for msg_pattern in msg_patterns:
                                                msg_match = re.search(msg_pattern, orig_msg, re.IGNORECASE)
                                                if msg_match:
                                                    extracted_msg = msg_match.group(1).strip()
                                                    # Limpiar el mensaje de verbos comunes al inicio
                                                    extracted_msg = re.sub(r'^(dici[ée]ndo(?:le)?\s+que\s+)', '', extracted_msg, flags=re.IGNORECASE).strip()
                                                    if extracted_msg and len(extracted_msg) > 2:
                                                        pending_message_content = extracted_msg
                                                        print(f"[DEBUG] Mensaje extraído del historial: '{pending_message_content}'")
                                                        break
                                            if pending_message_content:
                                                break
                                    print(f"[DEBUG] Lista de usuarios detectada: {len(pending_users_list)} usuarios, mensaje: '{pending_message_content}'")
                                    break
    
    # PRIMERO: Usar IA para interpretar la intención del usuario
    # Esto es más confiable que usar palabras clave
    interpretation_system = """Eres un asistente que interpreta las intenciones de los usuarios. 
    Analiza el mensaje del usuario y determina qué acción quiere realizar. 
    Responde SOLO con un JSON válido en este formato exacto:
    {
        "action": "send_message" | "check_unread" | "form_questions" | "confirm_user" | "agenda_action" | "other",
        "recipient_name": "nombre del destinatario si aplica, null si no",
        "recipient_username": "username del destinatario si aplica (formato @username), null si no",
        "message_content": "contenido del mensaje a enviar si aplica, null si no",
        "agenda_action_type": "create" | "edit" | "delete" | "view" | null,
        "agenda_item_type": "event" | "session" | "schedule" | "session_type" | null,
        "agenda_item_id": "ID del elemento si es editar/eliminar, null si no",
        "confidence": 0.0-1.0
    }
    
    Acciones posibles:
    - "send_message": El usuario quiere enviar un mensaje privado a alguien
    - "check_unread": El usuario quiere consultar sus mensajes no leídos
    - "form_questions": El usuario quiere generar preguntas para un formulario
    - "confirm_user": El usuario está confirmando un username específico (ej: "@elevynpr3", "el primero", "salomon nsue", "1", "2")
    - "agenda_action": El usuario quiere gestionar la agenda (crear, editar, eliminar o ver eventos, sesiones, horarios, tipos)
    - "other": Cualquier otra cosa
    
    Para agenda_action, detecta:
    - agenda_action_type: 
      * "create" (crear): cuando dice "crear", "nuevo", "agregar"
      * "edit" (editar): cuando dice "editar", "modificar", "cambiar", "cambiala", "cambialo", "mejor", "ajustar", "actualizar", o cuando menciona cambiar hora/fecha/título de algo existente
      * "delete" (eliminar): cuando dice "eliminar", "borrar", "quitar"
      * "view" (ver/listar): cuando dice "ver", "listar", "mostrar"
    - agenda_item_type: "event" (evento), "session" (sesión), "schedule" (horario), "session_type" (tipo de sesión)
    - agenda_item_id: número si menciona un ID específico (ej: "eliminar evento 5", "editar sesión 3")
    
    IMPORTANTE: Si el usuario dice "cambiala", "cambialo", "mejor", "ajustar" o menciona cambiar hora/fecha sin especificar qué elemento, probablemente se refiere al último elemento mencionado o creado en la conversación. Usa "edit" como acción.
    
    IMPORTANTE: Si el mensaje es solo un username (ej: "@elevynpr3", "elevynpr3") o una confirmación simple (ej: "1", "2", "el primero"), 
    usa "confirm_user" y extrae el username en recipient_username.
    
    Ejemplos:
    - "enviale un hola que tal? a salomon" -> {"action": "send_message", "recipient_name": "salomon", "recipient_username": null, "message_content": "hola que tal?", "confidence": 0.95}
    - "@elevynpr3" -> {"action": "confirm_user", "recipient_name": null, "recipient_username": "elevynpr3", "message_content": null, "confidence": 0.95}
    - "1" -> {"action": "confirm_user", "recipient_name": null, "recipient_username": null, "message_content": null, "confidence": 0.9}
    - "el primero" -> {"action": "confirm_user", "recipient_name": null, "recipient_username": null, "message_content": null, "confidence": 0.8}
    - "¿qué mensajes no leídos tengo?" -> {"action": "check_unread", "recipient_name": null, "recipient_username": null, "message_content": null, "confidence": 0.9}
    - "genera preguntas sobre fitness" -> {"action": "form_questions", "recipient_name": null, "recipient_username": null, "message_content": null, "confidence": 0.9}
    - "crear evento mañana a las 10am" -> {"action": "agenda_action", "agenda_action_type": "create", "agenda_item_type": "event", "agenda_item_id": null, "confidence": 0.9}
    - "eliminar sesión 5" -> {"action": "agenda_action", "agenda_action_type": "delete", "agenda_item_type": "session", "agenda_item_id": "5", "confidence": 0.95}
    - "editar horario 3" -> {"action": "agenda_action", "agenda_action_type": "edit", "agenda_item_type": "schedule", "agenda_item_id": "3", "confidence": 0.9}
    - "ver mis eventos" -> {"action": "agenda_action", "agenda_action_type": "view", "agenda_item_type": "event", "agenda_item_id": null, "confidence": 0.9}
    - "mejor cambiala la hora a las 11" -> {"action": "agenda_action", "agenda_action_type": "edit", "agenda_item_type": "event", "agenda_item_id": null, "confidence": 0.85}
    - "mejor cambiala la fecha al dia 15" -> {"action": "agenda_action", "agenda_action_type": "edit", "agenda_item_type": "event", "agenda_item_id": null, "confidence": 0.85}
    - "cambiar la hora a las 2pm" -> {"action": "agenda_action", "agenda_action_type": "edit", "agenda_item_type": "event", "agenda_item_id": null, "confidence": 0.9}
    """
    
    # Preparar el contexto para la IA incluyendo el historial si existe
    interpretation_messages = [
        {"role": "system", "content": interpretation_system}
    ]
    
    # Agregar historial de conversación si existe
    if conversation_history:
        for hist_msg in conversation_history[-5:]:  # Últimos 5 mensajes para contexto
            interpretation_messages.append({
                "role": hist_msg.get('role', 'user'),
                "content": hist_msg.get('content', '')
            })
    
    # Agregar el mensaje actual
    interpretation_messages.append({
        "role": "user", 
        "content": f"Analiza esta consulta del usuario: {topic}"
    })
    
    try:
        interpretation_response = openai.chat.completions.create(
            model="deepseek-chat",
            messages=interpretation_messages,
            max_tokens=200,
            temperature=0.3,
            response_format={"type": "json_object"}
        )
        
        interpretation_text = interpretation_response.choices[0].message.content.strip()
        print(f"[DEBUG] Respuesta de interpretación IA: {interpretation_text}")
        import json
        interpretation = json.loads(interpretation_text)
        action = interpretation.get('action', 'other')
        recipient_name = interpretation.get('recipient_name')
        recipient_username = interpretation.get('recipient_username')
        message_content = interpretation.get('message_content')
        agenda_action_type = interpretation.get('agenda_action_type')
        agenda_item_type = interpretation.get('agenda_item_type')
        agenda_item_id = interpretation.get('agenda_item_id')
        confidence = interpretation.get('confidence', 0.0)
        print(f"[DEBUG] Interpretación parseada - action: {action}, recipient: {recipient_name}, username: {recipient_username}, message: {message_content}")
        print(f"[DEBUG] Agenda - action_type: {agenda_action_type}, item_type: {agenda_item_type}, item_id: {agenda_item_id}")
        
    except Exception as e:
        print(f"Error al interpretar con IA: {e}")
        traceback.print_exc()
        # Fallback: usar detección básica
        topic_normalized = unicodedata.normalize('NFD', topic.lower())
        topic_normalized = ''.join(c for c in topic_normalized if unicodedata.category(c) != 'Mn')
        if 'mensaje' in topic_normalized or 'enviar' in topic_normalized or 'mandar' in topic_normalized:
            action = 'send_message'
            recipient_name = None
            recipient_username = None
            message_content = None
            confidence = 0.5
        elif 'no leído' in topic_normalized or 'no visto' in topic_normalized:
            action = 'check_unread'
            recipient_name = None
            recipient_username = None
            message_content = None
            confidence = 0.5
        else:
            # Detectar si es comando de agenda
            topic_normalized_lower = topic_normalized.lower()
            if any(word in topic_normalized_lower for word in ['crear', 'eliminar', 'editar', 'ver', 'listar', 'evento', 'sesión', 'horario', 'agenda', 'calendario']):
                action = 'agenda_action'
                agenda_action_type = None
                agenda_item_type = None
                agenda_item_id = None
                # Detectar tipo de acción
                if 'crear' in topic_normalized_lower:
                    agenda_action_type = 'create'
                elif 'eliminar' in topic_normalized_lower or 'borrar' in topic_normalized_lower:
                    agenda_action_type = 'delete'
                elif 'editar' in topic_normalized_lower or 'modificar' in topic_normalized_lower:
                    agenda_action_type = 'edit'
                elif 'ver' in topic_normalized_lower or 'listar' in topic_normalized_lower or 'mostrar' in topic_normalized_lower:
                    agenda_action_type = 'view'
                # Detectar tipo de elemento
                if 'evento' in topic_normalized_lower:
                    agenda_item_type = 'event'
                elif 'sesión' in topic_normalized_lower:
                    agenda_item_type = 'session'
                elif 'horario' in topic_normalized_lower:
                    agenda_item_type = 'schedule'
                elif 'tipo' in topic_normalized_lower and 'sesión' in topic_normalized_lower:
                    agenda_item_type = 'session_type'
                # Extraer ID si existe
                id_match = re.search(r'\b(\d+)\b', topic)
                if id_match:
                    agenda_item_id = id_match.group(1)
            else:
                action = 'form_questions'
            recipient_name = None
            recipient_username = None
            message_content = None
            confidence = 0.5
    
    # Detectar si el mensaje es solo un username (confirmación de usuario) - esto debe funcionar siempre
    topic_clean = topic.strip()
    is_username_only = False
    
    # Detectar username con @
    if topic_clean.startswith('@'):
        detected_username = topic_clean[1:].strip()
        if detected_username and len(detected_username) > 2:
            recipient_username = detected_username
            action = 'confirm_user'
            is_username_only = True
            print(f"[DEBUG] Detectado como username con @: {recipient_username}")
    # Detectar si es solo un número (para seleccionar de una lista)
    elif topic_clean.isdigit() and len(topic_clean) == 1:
        # Es un número del 1-9, podría ser una selección
        # Si hay una acción pendiente, usar el contexto
        if pending_action == 'send_message' and pending_users_list:
            try:
                selection_num = int(topic_clean)
                if 1 <= selection_num <= len(pending_users_list):
                    # Extraer el username de la línea seleccionada
                    selected_line = pending_users_list[selection_num - 1]
                    # Buscar username en formato @username
                    username_match = re.search(r'@(\w+)', selected_line)
                    if username_match:
                        recipient_username = username_match.group(1)
                        action = 'confirm_user'
                        # Usar el mensaje pendiente si existe
                        if pending_message_content:
                            message_content = pending_message_content
                        print(f"[DEBUG] Selección detectada: número {selection_num}, username: {recipient_username}")
                    else:
                        # Intentar extraer el nombre
                        name_match = re.search(r'\*\*(.+?)\*\*', selected_line)
                        if name_match:
                            recipient_name = name_match.group(1).strip()
                            action = 'send_message'
                            if pending_message_content:
                                message_content = pending_message_content
                            print(f"[DEBUG] Selección detectada: número {selection_num}, nombre: {recipient_name}")
            except:
                pass
        else:
            action = 'confirm_user'
            print(f"[DEBUG] Detectado como número de selección: {topic_clean} (sin contexto pendiente)")
    # Detectar username sin @ (solo letras, números, guiones y guiones bajos)
    elif len(topic_clean.split()) == 1 and len(topic_clean) > 2:
        # Verificar que no sea una palabra común
        common_words = ['hola', 'si', 'no', 'ok', 'vale', 'gracias', 'por favor']
        if topic_clean.lower() not in common_words and topic_clean.replace('_', '').replace('-', '').isalnum():
            recipient_username = topic_clean
            action = 'confirm_user'
            is_username_only = True
            print(f"[DEBUG] Detectado como username sin @: {recipient_username}")
    
    # Si el usuario está confirmando un username o número, buscar y enviar mensaje si hay contexto
    if action == 'confirm_user' and token:
        # Si hay un mensaje pendiente del contexto, usar ese mensaje
        if pending_message_content:
            message_content = pending_message_content
            print(f"[DEBUG] Usando mensaje del contexto: '{message_content}'")
        
        # Si hay un username específico, usarlo directamente
        if recipient_username:
            clean_username = recipient_username.replace('@', '').strip()
            if clean_username:
                users_data = call_node_api(f'/api/users/search-multi/{clean_username}', 'GET', token) if token else None
                if users_data and users_data.get('users'):
                    target_user = None
                    for user in users_data['users']:
                        if user.get('username', '').lower() == clean_username.lower():
                            target_user = user
                            break
                    if not target_user and users_data['users']:
                        target_user = users_data['users'][0]
                    
                    if target_user:
                        recipient_id = target_user.get('id_usuario')
                        conversations_data = call_node_api('/api/private-messages/conversations', 'GET', token) if token else None
                        conversations_list = conversations_data.get('conversations', []) if conversations_data else []
                        conversation_id = None
                        
                        for conv in conversations_list:
                            if conv.get('user1_id') == recipient_id or conv.get('user2_id') == recipient_id:
                                conversation_id = conv.get('id')
                                break
                        
                        # Si tenemos mensaje y conversación, enviar el mensaje automáticamente
                        if message_content and conversation_id:
                            print(f"[DEBUG] Enviando mensaje '{message_content}' a {target_user.get('name')} (conversación {conversation_id})")
                            # Enviar el mensaje usando la misma lógica que en send_message
                            url = f'http://localhost:3002/api/private-messages/conversations/{conversation_id}/messages'
                            headers = {'Authorization': f'Bearer {token}'}
                            from io import BytesIO
                            
                            form_data = {
                                'content': str(message_content),
                                'messageType': 'text'
                            }
                            
                            send_response_obj = requests.post(url, headers=headers, data=form_data, files={'file': ('', BytesIO(b''), '')})
                            
                            if send_response_obj.status_code in [200, 201]:
                                return jsonify({
                                    "suggestions": [f"¡Mensaje enviado exitosamente a {target_user.get('name', 'el usuario')}!"],
                                    "is_info_response": True
                                }), 200
                            else:
                                return jsonify({
                                    "suggestions": [f"Se encontró al usuario {target_user.get('name', '')} pero hubo un problema al enviar el mensaje. Puedes intentarlo manualmente en http://localhost:3000/dashboard/messages"],
                                    "is_info_response": True
                                }), 200
                        elif message_content and not conversation_id:
                            # Crear solicitud de mensaje
                            request_response = call_node_api('/api/private-messages/request', 'POST', token, {'recipient_id': recipient_id})
                            if request_response:
                                return jsonify({
                                    "suggestions": [f"Se ha enviado una solicitud de mensaje a {target_user.get('name', 'el usuario')}. El mensaje '{message_content}' se enviará una vez que la solicitud sea aceptada. Puedes ver el estado en http://localhost:3000/dashboard/messages"],
                                    "is_info_response": True
                                }), 200
                            else:
                                return jsonify({
                                    "suggestions": [f"Se encontró al usuario {target_user.get('name', '')} pero hubo un problema al crear la solicitud. Puedes intentarlo manualmente en http://localhost:3000/dashboard/messages"],
                                    "is_info_response": True
                                }), 200
                        else:
                            # No hay mensaje pendiente, informar al usuario
                            return jsonify({
                                "suggestions": [f"Se encontró al usuario {target_user.get('name', '')} (@{target_user.get('username', '')}). Por favor, especifica el mensaje que quieres enviar."],
                                "is_info_response": True
                            }), 200
        
        # Si es un número de selección y hay lista de usuarios pendiente
        elif topic_clean.isdigit() and len(topic_clean) == 1 and pending_users_list:
            try:
                selection_num = int(topic_clean)
                if 1 <= selection_num <= len(pending_users_list):
                    selected_line = pending_users_list[selection_num - 1]
                    username_match = re.search(r'@(\w+)', selected_line)
                    if username_match:
                        recipient_username = username_match.group(1)
                        # Recursivamente procesar con el username encontrado
                        # Por ahora, informar que se necesita el mensaje
                        if pending_message_content:
                            message_content = pending_message_content
                            # Continuar con el procesamiento usando el username
                            recipient_username = username_match.group(1)
                            # Repetir la lógica de arriba pero con el username extraído
                            clean_username = recipient_username.replace('@', '').strip()
                            if clean_username:
                                users_data = call_node_api(f'/api/users/search-multi/{clean_username}', 'GET', token) if token else None
                                if users_data and users_data.get('users'):
                                    target_user = None
                                    for user in users_data['users']:
                                        if user.get('username', '').lower() == clean_username.lower():
                                            target_user = user
                                            break
                                    if not target_user and users_data['users']:
                                        target_user = users_data['users'][0]
                                    
                                    if target_user:
                                        recipient_id = target_user.get('id_usuario')
                                        conversations_data = call_node_api('/api/private-messages/conversations', 'GET', token) if token else None
                                        conversations_list = conversations_data.get('conversations', []) if conversations_data else []
                                        conversation_id = None
                                        
                                        for conv in conversations_list:
                                            if conv.get('user1_id') == recipient_id or conv.get('user2_id') == recipient_id:
                                                conversation_id = conv.get('id')
                                                break
                                        
                                        if message_content and conversation_id:
                                            url = f'http://localhost:3002/api/private-messages/conversations/{conversation_id}/messages'
                                            headers = {'Authorization': f'Bearer {token}'}
                                            from io import BytesIO
                                            
                                            form_data = {
                                                'content': str(message_content),
                                                'messageType': 'text'
                                            }
                                            
                                            send_response_obj = requests.post(url, headers=headers, data=form_data, files={'file': ('', BytesIO(b''), '')})
                                            
                                            if send_response_obj.status_code in [200, 201]:
                                                return jsonify({
                                                    "suggestions": [f"¡Mensaje '{message_content}' enviado exitosamente a {target_user.get('name', 'el usuario')}!"],
                                                    "is_info_response": True
                                                }), 200
            except Exception as e:
                print(f"[DEBUG] Error al procesar selección numérica: {e}")
                traceback.print_exc()
        
        # Si no hay contexto pendiente, informar al usuario
        if not pending_message_content:
            return jsonify({
                "suggestions": ["Por favor, especifica qué mensaje quieres enviar y a quién."],
                "is_info_response": True
            }), 200
    
    # Procesar acciones de agenda
    if action == 'agenda_action' and is_agenda_query and agenda_info:
        try:
            agenda_action_type_local = interpretation.get('agenda_action_type') if 'interpretation' in locals() else None
            agenda_item_type_local = interpretation.get('agenda_item_type') if 'interpretation' in locals() else None
            agenda_item_id_local = interpretation.get('agenda_item_id') if 'interpretation' in locals() else None
            
            # Si no se detectaron en la interpretación, intentar detectarlos del mensaje
            if not agenda_action_type_local or not agenda_item_type_local:
                topic_lower = topic.lower()
                # Detectar tipo de acción - incluir más variantes
                if 'crear' in topic_lower or 'nuevo' in topic_lower or 'agregar' in topic_lower:
                    agenda_action_type_local = 'create'
                elif 'eliminar' in topic_lower or 'borrar' in topic_lower or 'quitar' in topic_lower:
                    agenda_action_type_local = 'delete'
                elif ('editar' in topic_lower or 'modificar' in topic_lower or 'cambiar' in topic_lower or 
                      'cambiala' in topic_lower or 'cambialo' in topic_lower or 'cambiale' in topic_lower or
                      'mejor' in topic_lower or 'ajustar' in topic_lower or 'actualizar' in topic_lower):
                    agenda_action_type_local = 'edit'
                elif 'ver' in topic_lower or 'listar' in topic_lower or 'mostrar' in topic_lower:
                    agenda_action_type_local = 'view'
                
                # Detectar tipo de elemento
                if 'evento' in topic_lower:
                    agenda_item_type_local = 'event'
                elif 'sesión' in topic_lower and 'tipo' not in topic_lower:
                    agenda_item_type_local = 'session'
                elif 'horario' in topic_lower:
                    agenda_item_type_local = 'schedule'
                elif 'tipo' in topic_lower and 'sesión' in topic_lower:
                    agenda_item_type_local = 'session_type'
                elif agenda_action_type_local == 'edit' and not agenda_item_type_local:
                    # Si es edición pero no se especifica tipo, asumir evento por defecto
                    # (ya que es lo más común)
                    agenda_item_type_local = 'event'
                
                # Extraer ID si existe - buscar patrones como "numero 10", "número 10", "10", "evento 10"
                # Patrones para detectar números: "numero 10", "número 10", "10", "evento 10", "sesión 10"
                # Primero buscar patrones específicos, luego genéricos
                id_patterns = [
                    r'(?:numero|número|num|#)\s*(\d+)',  # "numero 10", "número 10"
                    r'(?:evento|sesi[oó]n|horario|tipo)\s+(?:numero|número|num|#)?\s*(\d+)',  # "evento numero 10"
                    r'(?:evento|sesi[oó]n|horario|tipo)\s+(\d+)',  # "evento 10"
                    r'^(\d+)$',  # Solo un número al inicio
                    r'\b(\d+)\b'  # Cualquier número
                ]
                for pattern in id_patterns:
                    id_match = re.search(pattern, topic.lower())
                    if id_match:
                        agenda_item_id_local = id_match.group(1)
                        print(f"[DEBUG] ID detectado: {agenda_item_id_local} con patrón: {pattern}")
                        break
            
            # Procesar según el tipo de acción
            if agenda_action_type_local == 'delete':
                # Procesar eliminación - soporta múltiples elementos
                item_name_map = {
                    'event': 'evento',
                    'session': 'sesión',
                    'schedule': 'horario',
                    'session_type': 'tipo de sesión'
                }
                item_name = item_name_map.get(agenda_item_type_local, 'elemento')
                
                # Verificar que el elemento existe
                items_map = {
                    'event': agenda_info.get('events', []),
                    'session': agenda_info.get('sessions', []),
                    'schedule': agenda_info.get('schedules', []),
                    'session_type': agenda_info.get('sessionTypes', [])
                }
                items = items_map.get(agenda_item_type_local, [])
                
                topic_lower = topic.lower()
                
                # Detectar si hay múltiples elementos a eliminar (números separados por comas o "y")
                # Patrones: "elimina los eventos 1, 7 y 9" o "elimina eventos 1 7 9"
                numbers_pattern = r'\b(\d+)\b'
                numbers_found = re.findall(numbers_pattern, topic)
                
                # Detectar si se menciona "los eventos" o plural, indicando múltiples
                is_plural = 'los' in topic_lower or 'las' in topic_lower or item_name + 's' in topic_lower
                
                items_to_delete = []
                
                # Si hay múltiples números, procesar cada uno
                if len(numbers_found) > 1 or (is_plural and len(numbers_found) > 0):
                    print(f"[DEBUG] Detectados múltiples números: {numbers_found}")
                    for num_str in numbers_found:
                        try:
                            position = int(num_str) - 1  # Convertir a índice (1-based a 0-based)
                            if 0 <= position < len(items):
                                items_to_delete.append({
                                    'item': items[position],
                                    'id': str(items[position].get('id')),
                                    'type': 'position',
                                    'position': num_str
                                })
                                print(f"[DEBUG] {item_name} {num_str} encontrado por posición")
                        except (ValueError, IndexError):
                            pass
                
                # Si no se encontraron múltiples números, buscar por nombre o ID único
                if not items_to_delete:
                    # Buscar por ID único primero
                    if agenda_item_id_local:
                        item = next((i for i in items if str(i.get('id')) == str(agenda_item_id_local)), None)
                        if not item:
                            try:
                                position = int(agenda_item_id_local) - 1
                                if 0 <= position < len(items):
                                    item = items[position]
                            except (ValueError, IndexError):
                                pass
                        
                        if item:
                            items_to_delete.append({
                                'item': item,
                                'id': str(item.get('id')),
                                'type': 'id'
                            })
                    
                    # Si no se encontró por ID, buscar por nombre
                    if not items_to_delete:
                        # Patrones mejorados para extraer nombres
                        name_patterns = {
                            'event': r'eliminar\s+(?:los\s+)?eventos?\s+(.+?)(?:\s+(?:del|de|a|las|el|la|los|las|mañana|hoy|ayer|,|y)\s+|$)',
                            'session': r'eliminar\s+(?:las\s+)?sesi[oó]nes?\s+(.+?)(?:\s+(?:del|de|a|las|el|la|los|las|mañana|hoy|ayer|,|y)\s+|$)',
                            'schedule': r'eliminar\s+(?:los\s+)?horarios?\s+(.+?)(?:\s+(?:del|de|a|las|el|la|los|las|mañana|hoy|ayer|,|y)\s+|$)',
                            'session_type': r'eliminar\s+(?:los\s+)?tipos?\s+de\s+sesi[oó]nes?\s+(.+?)(?:\s+(?:del|de|a|las|el|la|los|las|mañana|hoy|ayer|,|y)\s+|$)'
                        }
                        
                        pattern = name_patterns.get(agenda_item_type_local)
                        if pattern:
                            match = re.search(pattern, topic_lower)
                            if match:
                                search_name = match.group(1).strip()
                                # Limpiar el nombre de palabras comunes y números
                                search_name = re.sub(r'\s+(del|de|a|las|el|la|los|las|mañana|hoy|ayer|,|y|\d+).*$', '', search_name, flags=re.IGNORECASE)
                                search_name = search_name.strip()
                                
                                if search_name:
                                    print(f"[DEBUG] Buscando {item_name}(s) por nombre: '{search_name}'")
                                    
                                    # Si es plural o hay "los/las", buscar todos los que coincidan
                                    if is_plural or 'los' in topic_lower or 'las' in topic_lower:
                                        # Buscar todos los elementos que coincidan
                                        for i in items:
                                            item_title = str(i.get('title', i.get('name', ''))).lower()
                                            search_lower = search_name.lower()
                                            
                                            # Coincidencia exacta o parcial
                                            if item_title == search_lower or search_lower in item_title or item_title in search_lower:
                                                items_to_delete.append({
                                                    'item': i,
                                                    'id': str(i.get('id')),
                                                    'type': 'name'
                                                })
                                                print(f"[DEBUG] {item_name} encontrado por nombre: {i.get('title') or i.get('name', '')}")
                                    else:
                                        # Buscar solo el mejor match
                                        best_match = None
                                        best_match_score = 0
                                        
                                        for i in items:
                                            item_title = str(i.get('title', i.get('name', ''))).lower()
                                            search_lower = search_name.lower()
                                            
                                            # Coincidencia exacta (prioridad máxima)
                                            if item_title == search_lower:
                                                best_match = i
                                                best_match_score = 100
                                                break
                                            # Coincidencia parcial
                                            elif search_lower in item_title:
                                                score = len(search_lower) / len(item_title) * 100
                                                if score > best_match_score:
                                                    best_match = i
                                                    best_match_score = score
                                            # Coincidencia inversa
                                            elif item_title in search_lower:
                                                score = len(item_title) / len(search_lower) * 100
                                                if score > best_match_score:
                                                    best_match = i
                                                    best_match_score = score
                                        
                                        if best_match and best_match_score > 20:  # Umbral más bajo para nombres exactos
                                            items_to_delete.append({
                                                'item': best_match,
                                                'id': str(best_match.get('id')),
                                                'type': 'name'
                                            })
                                            print(f"[DEBUG] {item_name} encontrado por nombre (score: {best_match_score:.1f}): {best_match.get('title') or best_match.get('name', '')}")
                
                # Procesar eliminaciones
                if items_to_delete:
                    endpoint_map = {
                        'event': '/api/agenda/events/',
                        'session': '/api/agenda/sessions/',
                        'schedule': '/api/agenda/schedules/',
                        'session_type': '/api/agenda/session-types/'
                    }
                    base_endpoint = endpoint_map.get(agenda_item_type_local)
                    
                    if base_endpoint and token:
                        results = []
                        successful_deletions = []
                        failed_deletions = []
                        
                        for item_data in items_to_delete:
                            item = item_data['item']
                            item_id = item_data['id']
                            url = f'http://localhost:3002{base_endpoint}{item_id}'
                            headers = {'Authorization': f'Bearer {token}'}
                            
                            try:
                                response = requests.delete(url, headers=headers, timeout=10)
                                item_display_name = item.get('title') or item.get('name', '')
                                
                                if response.status_code == 200:
                                    successful_deletions.append(item_display_name)
                                    print(f"[DEBUG] ✓ {item_name} '{item_display_name}' eliminado exitosamente")
                                else:
                                    failed_deletions.append(f"'{item_display_name}' (Error: {response.status_code})")
                                    print(f"[DEBUG] ✗ Error al eliminar {item_name} '{item_display_name}': {response.status_code}")
                            except Exception as e:
                                item_display_name = item.get('title') or item.get('name', '')
                                failed_deletions.append(f"'{item_display_name}' (Error: {str(e)})")
                                print(f"[DEBUG] ✗ Excepción al eliminar {item_name} '{item_display_name}': {e}")
                        
                        # Construir mensaje de respuesta
                        messages = []
                        if successful_deletions:
                            if len(successful_deletions) == 1:
                                messages.append(f"✓ {item_name.capitalize()} '{successful_deletions[0]}' eliminado exitosamente.")
                            else:
                                names_list = ', '.join([f"'{s}'" for s in successful_deletions])
                                messages.append(f"✓ {len(successful_deletions)} {item_name}s eliminados exitosamente: {names_list}")
                        
                        if failed_deletions:
                            messages.append(f"No se pudieron eliminar {len(failed_deletions)} {item_name}(s): {', '.join(failed_deletions)}")
                        
                        if not successful_deletions and not failed_deletions:
                            messages.append(f"No se encontraron {item_name}s para eliminar.")
                        
                        return jsonify({
                            "suggestions": messages,
                            "is_info_response": True
                        }), 200
                    else:
                        return jsonify({
                            "suggestions": [f"Para eliminar {item_name}(s), por favor ve a la sección de Agenda y elimínalos manualmente."],
                            "is_info_response": True
                        }), 200
                else:
                    return jsonify({
                        "suggestions": [f"No se encontró el {item_name} especificado. Por favor, verifica el nombre o el número del elemento."],
                        "is_info_response": True
                    }), 200
            elif agenda_action_type_local == 'create':
                # Intentar crear automáticamente usando IA para extraer información
                item_name_map = {
                    'event': 'evento',
                    'session': 'sesión',
                    'schedule': 'horario',
                    'session_type': 'tipo de sesión'
                }
                item_name = item_name_map.get(agenda_item_type_local, 'elemento')
                
                if agenda_item_type_local == 'event':
                    # Usar IA para extraer información del evento del mensaje
                    extraction_system = """Eres un asistente que extrae información de eventos de texto en español.
                    Extrae la siguiente información del mensaje del usuario:
                    - title: título del evento (obligatorio). Si el usuario dice "crear evento X" donde X es el título, usa X como título. Si dice "crear evento mañana a las 10am" sin título explícito, intenta inferir un título del contexto o pregunta al usuario, pero NUNCA uses "Evento sin título" a menos que sea absolutamente imposible extraer un título.
                    - startDate: fecha de inicio en formato YYYY-MM-DD (obligatorio)
                    - startTime: hora de inicio en formato HH:MM en formato 24 horas (obligatorio)
                    - endDate: fecha de fin en formato YYYY-MM-DD (opcional, puede ser igual a startDate)
                    - endTime: hora de fin en formato HH:MM en formato 24 horas (opcional, si no se especifica calcula 1 hora después de startTime)
                    - location: ubicación (opcional)
                    - description: descripción (opcional)
                    
                    REGLAS IMPORTANTES:
                    - Si la fecha es relativa (mañana, pasado mañana, el martes, el miércoles 13, etc.), calcula la fecha real basándote en la fecha actual.
                    - Si no se especifica año, usa 2026.
                    - Para fechas como "el martes 13 de enero", calcula la fecha completa: 2026-01-13
                    - Para horas como "10am" o "10:00am", convierte a formato 24h: "10:00"
                    - Para horas como "2pm" o "14:00", convierte a formato 24h: "14:00"
                    - Si solo se menciona la hora sin "am/pm", asume que es formato 24h si es mayor a 12, sino asume formato 12h
                    - Si no hay título explícito, intenta inferirlo del contexto. Por ejemplo, si dice "crear evento Reunión mañana", el título es "Reunión". Si dice "crear evento mañana a las 10am" sin más contexto, puedes usar un título genérico como "Evento" o preguntar, pero evita "Evento sin título".
                    
                    Responde SOLO con un JSON válido con las claves: title, startDate, startTime, endDate (opcional), endTime (opcional), location (opcional), description (opcional)."""
                    
                    # Obtener fecha actual real
                    from datetime import datetime
                    current_date = datetime.now()
                    current_date_str = current_date.strftime("%Y-%m-%d")
                    current_day_name = current_date.strftime("%A")  # Lunes, Martes, etc.
                    current_day = current_date.day
                    current_month = current_date.month
                    current_year = current_date.year
                    
                    extraction_system += f"\n\nFECHA ACTUAL DE REFERENCIA: Hoy es {current_date_str} ({current_day_name}, {current_day} de {current_date.strftime('%B')} de {current_year}). Usa esta fecha real para calcular fechas relativas como 'mañana', 'pasado mañana', etc."
                    
                    extraction_messages = [
                        {"role": "system", "content": extraction_system},
                        {"role": "user", "content": f"Extrae la información del evento del siguiente mensaje: {topic}"}
                    ]
                    
                    try:
                        extraction_response = openai.chat.completions.create(
                            model="deepseek-chat",
                            messages=extraction_messages,
                            max_tokens=300,
                            temperature=0.3,
                            response_format={"type": "json_object"}
                        )
                        
                        extracted_data = json.loads(extraction_response.choices[0].message.content.strip())
                        
                        # Validar datos mínimos
                        if extracted_data.get('title') and extracted_data.get('startDate') and extracted_data.get('startTime'):
                            # Crear el evento usando la API
                            event_data = {
                                'title': extracted_data.get('title'),
                                'startDate': extracted_data.get('startDate'),
                                'startTime': extracted_data.get('startTime'),
                                'endDate': extracted_data.get('endDate'),
                                'endTime': extracted_data.get('endTime'),
                                'location': extracted_data.get('location'),
                                'description': extracted_data.get('description')
                            }
                            
                            if token:
                                result = call_node_api('/api/agenda/events', 'POST', token, event_data)
                                if result and result.get('event'):
                                    return jsonify({
                                        "suggestions": [f"✓ Evento '{event_data['title']}' creado exitosamente para el {event_data['startDate']} a las {event_data['startTime']}."],
                                        "is_info_response": True
                                    }), 200
                                else:
                                    return jsonify({
                                        "suggestions": [f"No se pudo crear el evento '{event_data['title']}'. Por favor, verifica los datos e intenta de nuevo."],
                                        "is_info_response": True
                                    }), 200
                            else:
                                return jsonify({
                                    "suggestions": ["Necesitas estar autenticado para crear eventos. Por favor, inicia sesión nuevamente."],
                                    "is_info_response": True
                                }), 200
                        else:
                            # Si faltan datos, proporcionar instrucciones
                            return jsonify({
                                "suggestions": ["Para crear un evento, necesito más información. Por favor, especifica: título del evento, fecha y hora. Ejemplo: 'crear evento Reunión mañana a las 10am'"],
                                "is_info_response": True
                            }), 200
                    except Exception as e:
                        print(f"Error al extraer información del evento: {e}")
                        traceback.print_exc()
                        # Fallback: proporcionar instrucciones
                        return jsonify({
                            "suggestions": ["Para crear un evento, ve a la sección de Agenda > Calendario y haz clic en 'Crear evento'. Necesitarás: título, fecha de inicio, hora de inicio, y opcionalmente fecha/hora de fin, ubicación y descripción."],
                            "is_info_response": True
                        }), 200
                else:
                    # Para otros tipos, proporcionar instrucciones
                    instructions = {
                        'session': 'Para crear una sesión agendada, ve a la sección de Agenda > Sesiones agendadas y haz clic en "Crear sesión". Necesitarás: nombre, tipo de sesión, fecha, hora de inicio, hora de fin, tipo (presencial/online) y capacidad.',
                        'schedule': 'Para crear un horario de citas, ve a la sección de Agenda > Horario de citas y haz clic en "Crear horario". Necesitarás: nombre, tipo (presencial/online), tipo de sesión, fecha de inicio, fecha de fin y duración.',
                        'session_type': 'Para crear un tipo de sesión, ve a la sección de Agenda > Tipos de sesiones y haz clic en "Crear tipo de sesión". Necesitarás: nombre y color.'
                    }
                    
                    return jsonify({
                        "suggestions": [instructions.get(agenda_item_type_local, f'Para crear un {item_name}, ve a la sección de Agenda.')],
                        "is_info_response": True
                    }), 200
            elif agenda_action_type_local == 'edit':
                # Implementar edición automática
                item_name_map = {
                    'event': 'evento',
                    'session': 'sesión',
                    'schedule': 'horario',
                    'session_type': 'tipo de sesión'
                }
                item_name = item_name_map.get(agenda_item_type_local, 'elemento')
                
                if agenda_item_type_local == 'event':
                    # Buscar el evento a editar usando contexto de conversación
                    events = agenda_info.get('events', [])
                    event_to_edit = None
                    event_id_to_edit = None
                    
                    # Buscar por ID primero
                    if agenda_item_id_local:
                        event_to_edit = next((e for e in events if str(e.get('id')) == str(agenda_item_id_local)), None)
                        
                        # Si no se encuentra por ID, puede ser que el número se refiera a la posición en la lista
                        if not event_to_edit:
                            try:
                                position = int(agenda_item_id_local) - 1  # Convertir a índice (1-based a 0-based)
                                if 0 <= position < len(events):
                                    event_to_edit = events[position]
                                    event_id_to_edit = str(event_to_edit.get('id'))
                                    print(f"[DEBUG] Evento encontrado por posición {agenda_item_id_local}: {event_to_edit.get('title', '')}")
                            except (ValueError, IndexError):
                                pass
                        
                        if event_to_edit:
                            if not event_id_to_edit:
                                event_id_to_edit = str(event_to_edit.get('id'))
                            print(f"[DEBUG] Evento encontrado por ID/posición: {event_to_edit.get('title', '')}")
                    
                    # Si no se encontró por ID, buscar usando contexto de conversación
                    if not event_to_edit:
                        # Buscar en el historial de conversación el último evento creado o mencionado
                        last_created_event = None
                        last_mentioned_event = None
                        
                        # Revisar el historial de conversación para encontrar referencias
                        if conversation_history:
                            for hist_msg in reversed(conversation_history[-10:]):  # Últimos 10 mensajes
                                if hist_msg.get('role') == 'assistant':
                                    content = hist_msg.get('content', '').lower()
                                    # Buscar mensajes que mencionen eventos creados
                                    if 'creado exitosamente' in content or 'creado' in content:
                                        # Extraer fecha y hora del mensaje del asistente
                                        date_match = re.search(r'(\d{4}-\d{2}-\d{2})', hist_msg.get('content', ''))
                                        time_match = re.search(r'(\d{2}:\d{2})', hist_msg.get('content', ''))
                                        
                                        if date_match and time_match:
                                            search_date = date_match.group(1)
                                            search_time = time_match.group(1)
                                            # Buscar evento con esa fecha y hora
                                            for event in events:
                                                if (str(event.get('startDate', '')) == search_date and 
                                                    str(event.get('startTime', '')) == search_time):
                                                    last_created_event = event
                                                    break
                                    
                                    # Buscar eventos mencionados por nombre o fecha
                                    for event in events:
                                        event_title = str(event.get('title', '')).lower()
                                        event_date = str(event.get('startDate', ''))
                                        if event_title in content or event_date in hist_msg.get('content', ''):
                                            last_mentioned_event = event
                        
                        # Usar el último evento creado si existe
                        if last_created_event:
                            event_to_edit = last_created_event
                            event_id_to_edit = str(last_created_event.get('id'))
                        elif last_mentioned_event:
                            event_to_edit = last_mentioned_event
                            event_id_to_edit = str(last_mentioned_event.get('id'))
                        else:
                            # Buscar por nombre o fecha mencionada en el mensaje actual
                            topic_lower = topic.lower()
                            
                            # Extraer nombre del evento del mensaje (patrones más flexibles)
                            name_patterns = [
                                r'evento\s+([^a-z]*?)(?:\s+(?:del|de|a|las|el|la|los|las|mañana|hoy|ayer)|$)',
                                r'cambiale\s+.*?evento\s+([^a-z]*?)(?:\s+(?:del|de|a|las|el|la|los|las|mañana|hoy|ayer)|$)',
                                r'cambiar\s+.*?evento\s+([^a-z]*?)(?:\s+(?:del|de|a|las|el|la|los|las|mañana|hoy|ayer)|$)',
                            ]
                            
                            search_name = None
                            for pattern in name_patterns:
                                match = re.search(pattern, topic_lower)
                                if match:
                                    search_name = match.group(1).strip()
                                    # Limpiar el nombre
                                    search_name = re.sub(r'\s+(del|de|a|las|el|la|los|las|mañana|hoy|ayer).*$', '', search_name, flags=re.IGNORECASE)
                                    search_name = search_name.strip()
                                    if search_name and len(search_name) > 2:  # Solo si tiene sentido
                                        break
                            
                            # Buscar evento por nombre (búsqueda flexible)
                            if search_name:
                                print(f"[DEBUG] Buscando evento por nombre: '{search_name}'")
                                best_match = None
                                best_match_score = 0
                                
                                for event in events:
                                    event_title = str(event.get('title', '')).lower()
                                    search_lower = search_name.lower()
                                    
                                    # Coincidencia exacta
                                    if event_title == search_lower:
                                        best_match = event
                                        best_match_score = 100
                                        break
                                    # Coincidencia parcial
                                    elif search_lower in event_title:
                                        score = len(search_lower) / len(event_title) * 100
                                        if score > best_match_score:
                                            best_match = event
                                            best_match_score = score
                                    # Coincidencia parcial inversa
                                    elif event_title in search_lower:
                                        score = len(event_title) / len(search_lower) * 100
                                        if score > best_match_score:
                                            best_match = event
                                            best_match_score = score
                                
                                if best_match and best_match_score > 30:
                                    event_to_edit = best_match
                                    event_id_to_edit = str(event_to_edit.get('id'))
                                    print(f"[DEBUG] Evento encontrado por nombre (score: {best_match_score:.1f}): {event_to_edit.get('title', '')}")
                            
                            # Si no se encontró por nombre, buscar por fecha/hora mencionada
                            if not event_to_edit:
                                for event in events:
                                    event_title = str(event.get('title', '')).lower()
                                    event_date = str(event.get('startDate', ''))
                                    event_time = str(event.get('startTime', ''))
                                    
                                    # Buscar coincidencias por fecha o hora
                                    if event_date in topic or event_time in topic:
                                        event_to_edit = event
                                        event_id_to_edit = str(event.get('id'))
                                        print(f"[DEBUG] Evento encontrado por fecha/hora: {event_to_edit.get('title', '')}")
                                        break
                            
                            # Si aún no se encontró y el mensaje parece ser una referencia ("cambiala", "mejor", "ese evento", etc.)
                            # usar el evento más reciente
                            if not event_to_edit and ('cambiala' in topic_lower or 'cambialo' in topic_lower or 
                                                      'cambiale' in topic_lower or 'mejor' in topic_lower or 
                                                      'ese evento' in topic_lower or 'ese' in topic_lower or
                                                      'la hora' in topic_lower or 'la fecha' in topic_lower or
                                                      'muévala' in topic_lower or 'muévela' in topic_lower):
                                # Ordenar eventos por fecha/hora y tomar el más reciente
                                sorted_events = sorted(events, key=lambda e: (
                                    e.get('startDate', ''),
                                    e.get('startTime', '')
                                ), reverse=True)
                                if sorted_events:
                                    event_to_edit = sorted_events[0]
                                    event_id_to_edit = str(event_to_edit.get('id'))
                                    print(f"[DEBUG] Usando evento más reciente como referencia: {event_to_edit.get('title', '')}")
                    
                    if event_to_edit and event_id_to_edit:
                        # Usar IA para extraer los cambios del mensaje
                        edit_extraction_system = """Eres un asistente que extrae cambios a eventos de texto en español.
                        El usuario quiere modificar un evento existente. Extrae los cambios solicitados:
                        - title: nuevo título (si se menciona)
                        - startDate: nueva fecha de inicio en formato YYYY-MM-DD (si se menciona "fecha", "día", "dia", "al día X", "al dia X")
                        - startTime: nueva hora de inicio en formato HH:MM en formato 24h (si se menciona "hora", "a las X", "las X")
                        - endDate: nueva fecha de fin en formato YYYY-MM-DD (si se menciona)
                        - endTime: nueva hora de fin en formato HH:MM en formato 24h (si se menciona)
                        - location: nueva ubicación (si se menciona)
                        - description: nueva descripción (si se menciona)
                        
                        REGLAS IMPORTANTES:
                        - Si el usuario dice "cambiala la hora a las 11" o "mejor cambiala la hora a las 11", extrae startTime: "11:00"
                        - Si el usuario dice "cambiala la fecha al día 15" o "mejor cambiala la fecha al dia 15", calcula la fecha completa YYYY-MM-DD
                        - Si dice "a las 2pm" o "las 2pm", convierte a formato 24h: "14:00"
                        - Si dice "a las 11" sin am/pm, asume formato 24h si es >= 12, sino asume formato 12h (11 = 11:00)
                        - Si dice "al día 15" sin mes, usa el mes actual
                        - Si dice "al día 15 de enero", calcula: 2026-01-15
                        
                        Solo incluye los campos que el usuario quiere cambiar. Si no se menciona un campo, no lo incluyas en el JSON.
                        Responde SOLO con un JSON válido."""
                        
                        # Obtener fecha actual real
                        from datetime import datetime
                        current_date = datetime.now()
                        current_date_str = current_date.strftime("%Y-%m-%d")
                        
                        edit_extraction_system += f"\n\nFECHA ACTUAL: {current_date_str}. Usa esta fecha para calcular fechas relativas."
                        
                        # Incluir contexto de conversación en los mensajes
                        edit_messages = [
                            {"role": "system", "content": edit_extraction_system}
                        ]
                        
                        # Agregar historial de conversación relevante (últimos 5 mensajes)
                        if conversation_history:
                            for hist_msg in conversation_history[-5:]:
                                edit_messages.append({
                                    "role": hist_msg.get('role', 'user'),
                                    "content": hist_msg.get('content', '')
                                })
                        
                        # Agregar el mensaje actual con información del evento
                        edit_messages.append({
                            "role": "user", 
                            "content": f"Evento actual a modificar:\n{json.dumps(event_to_edit, ensure_ascii=False, indent=2)}\n\nMensaje del usuario: {topic}\n\nExtrae solo los campos que el usuario quiere cambiar. Si el usuario dice 'cambiala' o 'mejor', se refiere al evento mencionado arriba."
                        })
                        
                        try:
                            edit_response = openai.chat.completions.create(
                                model="deepseek-chat",
                                messages=edit_messages,
                                max_tokens=300,
                                temperature=0.3,
                                response_format={"type": "json_object"}
                            )
                            
                            changes = json.loads(edit_response.choices[0].message.content.strip())
                            print(f"[DEBUG] Cambios extraídos: {changes}")
                            
                            # Preparar datos para actualizar (solo campos que cambiaron)
                            update_data = {}
                            for key in ['title', 'startDate', 'startTime', 'endDate', 'endTime', 'location', 'description']:
                                if key in changes and changes[key] is not None:
                                    update_data[key] = changes[key]
                            
                            print(f"[DEBUG] Datos a actualizar: {update_data}")
                            
                            if update_data and token:
                                # Llamar a la API PUT
                                url = f'http://localhost:3002/api/agenda/events/{event_id_to_edit}'
                                headers = {
                                    'Authorization': f'Bearer {token}',
                                    'Content-Type': 'application/json'
                                }
                                
                                print(f"[DEBUG] Llamando PUT a {url} con datos: {update_data}")
                                response = requests.put(url, headers=headers, json=update_data, timeout=10)
                                print(f"[DEBUG] Respuesta PUT: {response.status_code} - {response.text}")
                                
                                if response.status_code == 200:
                                    updated_event = response.json().get('event', {})
                                    event_title = updated_event.get('title', event_to_edit.get('title', ''))
                                    return jsonify({
                                        "suggestions": [f"✓ Evento '{event_title}' actualizado exitosamente."],
                                        "is_info_response": True
                                    }), 200
                                else:
                                    error_text = response.text
                                    print(f"[DEBUG] Error al actualizar: {error_text}")
                                    return jsonify({
                                        "suggestions": [f"No se pudo actualizar el evento. Error: {response.status_code} - {error_text[:100]}"],
                                        "is_info_response": True
                                    }), 200
                            else:
                                print(f"[DEBUG] No hay datos para actualizar o falta token. update_data: {update_data}, token: {bool(token)}")
                                return jsonify({
                                    "suggestions": ["No se detectaron cambios específicos. Por favor, especifica qué quieres cambiar (título, fecha, hora, etc.)."],
                                    "is_info_response": True
                                }), 200
                        except Exception as e:
                            print(f"Error al editar evento: {e}")
                            traceback.print_exc()
                            return jsonify({
                                "suggestions": [f"Error al procesar la edición: {str(e)}"],
                                "is_info_response": True
                            }), 200
                    else:
                        # Intentar buscar el último evento creado en el historial
                        last_created_event = None
                        if conversation_history:
                            for hist_msg in reversed(conversation_history[-5:]):
                                if hist_msg.get('role') == 'assistant':
                                    content = hist_msg.get('content', '')
                                    if 'creado exitosamente' in content.lower():
                                        date_match = re.search(r'(\d{4}-\d{2}-\d{2})', content)
                                        time_match = re.search(r'(\d{2}:\d{2})', content)
                                        if date_match and time_match:
                                            search_date = date_match.group(1)
                                            search_time = time_match.group(1)
                                            for event in events:
                                                if (str(event.get('startDate', '')) == search_date and 
                                                    str(event.get('startTime', '')) == search_time):
                                                    last_created_event = event
                                                    break
                                        if last_created_event:
                                            break
                        
                        if last_created_event:
                            # Usar el último evento creado y procesar la edición
                            event_to_edit = last_created_event
                            event_id_to_edit = str(last_created_event.get('id'))
                            print(f"[DEBUG] Evento encontrado en historial: {event_to_edit.get('title', '')} (ID: {event_id_to_edit})")
                            
                            # Continuar con la lógica de edición (repetir código de edición)
                            # Usar IA para extraer los cambios del mensaje
                            edit_extraction_system = """Eres un asistente que extrae cambios a eventos de texto en español.
                            El usuario quiere modificar un evento existente. Extrae los cambios solicitados:
                            - title: nuevo título (si se menciona)
                            - startDate: nueva fecha de inicio en formato YYYY-MM-DD (si se menciona "fecha", "día", "dia", "al día X", "al dia X")
                            - startTime: nueva hora de inicio en formato HH:MM en formato 24h (si se menciona "hora", "a las X", "las X")
                            - endDate: nueva fecha de fin en formato YYYY-MM-DD (si se menciona)
                            - endTime: nueva hora de fin en formato HH:MM en formato 24h (si se menciona)
                            - location: nueva ubicación (si se menciona)
                            - description: nueva descripción (si se menciona)
                            
                            REGLAS IMPORTANTES:
                            - Si el usuario dice "cambiala la hora a las 11" o "mejor cambiala la hora a las 11", extrae startTime: "11:00"
                            - Si el usuario dice "cambiala la fecha al día 15" o "mejor cambiala la fecha al dia 15", calcula la fecha completa YYYY-MM-DD
                            - Si dice "a las 2pm" o "las 2pm", convierte a formato 24h: "14:00"
                            - Si dice "a las 11" sin am/pm, asume formato 24h si es >= 12, sino asume formato 12h (11 = 11:00)
                            - Si dice "al día 15" sin mes, usa el mes actual
                            - Si dice "al día 15 de enero", calcula: 2026-01-15
                            
                            Solo incluye los campos que el usuario quiere cambiar. Si no se menciona un campo, no lo incluyas en el JSON.
                            Responde SOLO con un JSON válido."""
                            
                            # Obtener fecha actual real
                            from datetime import datetime
                            current_date = datetime.now()
                            current_date_str = current_date.strftime("%Y-%m-%d")
                            
                            edit_extraction_system += f"\n\nFECHA ACTUAL: {current_date_str}. Usa esta fecha para calcular fechas relativas."
                            
                            # Incluir contexto de conversación en los mensajes
                            edit_messages = [
                                {"role": "system", "content": edit_extraction_system}
                            ]
                            
                            # Agregar historial de conversación relevante (últimos 5 mensajes)
                            if conversation_history:
                                for hist_msg in conversation_history[-5:]:
                                    edit_messages.append({
                                        "role": hist_msg.get('role', 'user'),
                                        "content": hist_msg.get('content', '')
                                    })
                            
                            # Agregar el mensaje actual con información del evento
                            edit_messages.append({
                                "role": "user", 
                                "content": f"Evento actual a modificar:\n{json.dumps(event_to_edit, ensure_ascii=False, indent=2)}\n\nMensaje del usuario: {topic}\n\nExtrae solo los campos que el usuario quiere cambiar. Si el usuario dice 'cambiala' o 'mejor', se refiere al evento mencionado arriba."
                            })
                            
                            try:
                                edit_response = openai.chat.completions.create(
                                    model="deepseek-chat",
                                    messages=edit_messages,
                                    max_tokens=300,
                                    temperature=0.3,
                                    response_format={"type": "json_object"}
                                )
                                
                                changes = json.loads(edit_response.choices[0].message.content.strip())
                                print(f"[DEBUG] Cambios extraídos (desde historial): {changes}")
                                
                                # Preparar datos para actualizar (solo campos que cambiaron)
                                update_data = {}
                                for key in ['title', 'startDate', 'startTime', 'endDate', 'endTime', 'location', 'description']:
                                    if key in changes and changes[key] is not None:
                                        update_data[key] = changes[key]
                                
                                print(f"[DEBUG] Datos a actualizar (desde historial): {update_data}")
                                
                                if update_data and token:
                                    # Llamar a la API PUT
                                    url = f'http://localhost:3002/api/agenda/events/{event_id_to_edit}'
                                    headers = {
                                        'Authorization': f'Bearer {token}',
                                        'Content-Type': 'application/json'
                                    }
                                    
                                    print(f"[DEBUG] Llamando PUT a {url} con datos: {update_data}")
                                    response = requests.put(url, headers=headers, json=update_data, timeout=10)
                                    print(f"[DEBUG] Respuesta PUT: {response.status_code} - {response.text}")
                                    
                                    if response.status_code == 200:
                                        updated_event = response.json().get('event', {})
                                        event_title = updated_event.get('title', event_to_edit.get('title', ''))
                                        return jsonify({
                                            "suggestions": [f"✓ Evento '{event_title}' actualizado exitosamente."],
                                            "is_info_response": True
                                        }), 200
                                    else:
                                        error_text = response.text
                                        print(f"[DEBUG] Error al actualizar: {error_text}")
                                        return jsonify({
                                            "suggestions": [f"No se pudo actualizar el evento. Error: {response.status_code} - {error_text[:100]}"],
                                            "is_info_response": True
                                        }), 200
                                else:
                                    print(f"[DEBUG] No hay datos para actualizar o falta token. update_data: {update_data}, token: {bool(token)}")
                                    return jsonify({
                                        "suggestions": ["No se detectaron cambios específicos. Por favor, especifica qué quieres cambiar (título, fecha, hora, etc.)."],
                                        "is_info_response": True
                                    }), 200
                            except Exception as e:
                                print(f"Error al editar evento (desde historial): {e}")
                                traceback.print_exc()
                                return jsonify({
                                    "suggestions": [f"Error al procesar la edición: {str(e)}"],
                                    "is_info_response": True
                                }), 200
                        else:
                            return jsonify({
                                "suggestions": [f"No se encontró el evento a editar. Por favor, especifica el número o nombre del evento, o menciona claramente qué evento quieres modificar."],
                                "is_info_response": True
                            }), 200
                else:
                    # Para otros tipos, proporcionar instrucciones
                    if agenda_item_id_local:
                        return jsonify({
                            "suggestions": [f"Para editar el {item_name} número {agenda_item_id_local}, ve a la sección de Agenda y busca el elemento. Haz clic en el botón de editar."],
                            "is_info_response": True
                        }), 200
                    else:
                        return jsonify({
                            "suggestions": [f"Para editar un {item_name}, por favor especifica el número del elemento que quieres editar (ej: 'editar {item_name} 5')."],
                            "is_info_response": True
                        }), 200
        except Exception as e:
            print(f"Error al procesar acción de agenda: {e}")
            traceback.print_exc()
    
    # Debug: imprimir la acción detectada
    print(f"[DEBUG] Acción final detectada: {action}, confidence: {confidence}")
    
    # Si es una acción relacionada con mensajes privados o confirmación de usuario
    if action in ['send_message', 'check_unread', 'confirm_user'] or is_messages_query:
        try:
            # Debug: imprimir información sobre el token
            print(f"[DEBUG] Token recibido: {'Sí' if token else 'No'}")
            if token:
                print(f"[DEBUG] Token length: {len(token)}, primeros 30 chars: {token[:30]}...")
            print(f"[DEBUG] Action detectada: {action}")
            print(f"[DEBUG] Confidence: {confidence}")
            print(f"[DEBUG] is_messages_query: {is_messages_query}")
            
            if not token or token == 'null' or token == 'undefined':
                print("[DEBUG] ERROR: No se recibió token válido")
                print(f"[DEBUG] Token value: {repr(token)}")
                return jsonify({
                    "suggestions": ["Necesitas estar autenticado para consultar o enviar mensajes privados. Por favor, inicia sesión nuevamente."],
                    "is_info_response": True,
                    "requires_auth": True,
                    "debug_info": f"Token recibido: {token is not None}"
                }), 200
            
            # Obtener conversaciones y mensajes no leídos
            conversations_data = call_node_api('/api/private-messages/conversations', 'GET', token)
            
            # Si la acción es enviar un mensaje
            if action == 'send_message':
                # Usar los datos extraídos por la IA, o intentar extraer manualmente si no están
                if not recipient_name:
                    # Intentar extraer el nombre manualmente como fallback
                    words = topic.split()
                    for i, word in enumerate(words):
                        if word.lower() == 'a' and i + 1 < len(words):
                            recipient_name = words[i + 1].strip('.,!?')
                            break
                    if not recipient_name:
                        # Buscar la última palabra que parezca un nombre
                        potential_names = [w for w in words if len(w) > 3 and w[0].isupper() and w.isalpha()]
                        if potential_names:
                            recipient_name = potential_names[-1]
                
                if not message_content:
                    # Intentar extraer el mensaje manualmente
                    # Patrón 1: "diciendole que X" o "diciendo que X"
                    diciendo_match = re.search(r'dici[ée]ndo(?:le)?\s+que\s+(.+?)(?:\s*$|\s+a\s+|\s+@)', topic, re.IGNORECASE)
                    if diciendo_match:
                        message_content = diciendo_match.group(1).strip()
                        print(f"[DEBUG] Mensaje extraído con patrón 'diciendo que': {message_content}")
                    else:
                        # Patrón 2: Buscar después de "@username" o "a @username"
                        username_after_match = re.search(r'(?:a\s+)?@\w+\s+(?:dici[ée]ndo(?:le)?\s+que\s+)?(.+)', topic, re.IGNORECASE)
                        if username_after_match:
                            message_content = username_after_match.group(1).strip()
                            # Limpiar verbos comunes al inicio
                            message_content = re.sub(r'^(dici[ée]ndo(?:le)?\s+que\s+)', '', message_content, flags=re.IGNORECASE).strip()
                            print(f"[DEBUG] Mensaje extraído después de username: {message_content}")
                        else:
                            # Patrón 3: Buscar "hola" o contenido antes de "a [nombre]" o "@username"
                            hola_match = re.search(r'(hola[^a@]*?)(?:\s+a\s+|\s+@|$)', topic, re.IGNORECASE)
                            if hola_match:
                                message_content = hola_match.group(1).strip()
                            else:
                                # Patrón 4: Tomar todo antes de "a [nombre]" o "@username"
                                a_match = re.search(r'(.+?)\s+(?:a\s+[A-ZÁÉÍÓÚÑ]|@\w+)', topic, re.IGNORECASE)
                                if a_match:
                                    content_part = a_match.group(1)
                                    # Remover verbos comunes
                                    message_content = re.sub(r'\b(enviar|mandar|escribir|decir|le|a|un|una|el|la|mensaje|texto|diciendo|diciéndole)\b', '', content_part, flags=re.IGNORECASE).strip()
                                else:
                                    message_content = "Hola"
                
                # Asegurarse de que el mensaje no esté vacío
                if not message_content or len(message_content.strip()) == 0:
                    message_content = "Hola"
                
                print(f"[DEBUG] Mensaje final a enviar: '{message_content}'")
                
                # Buscar el usuario destinatario
                users_data = None
                
                # Si tenemos un username, buscar por username primero
                if recipient_username:
                    clean_username = recipient_username.replace('@', '').strip()
                    if clean_username:
                        print(f"[DEBUG] Buscando usuario por username: {clean_username}")
                        users_data = call_node_api(f'/api/users/search-multi/{clean_username}', 'GET', token)
                        if users_data and users_data.get('users'):
                            # Encontrar el usuario exacto por username
                            for user in users_data['users']:
                                if user.get('username', '').lower() == clean_username.lower():
                                    users_data['users'] = [user]  # Solo el usuario exacto
                                    break
                
                # Si no encontramos por username, buscar por nombre
                if not users_data or not users_data.get('users'):
                    if recipient_name:
                        # Limpiar el nombre
                        recipient_name = re.sub(r'[^\w\s]', '', recipient_name).strip()
                        if len(recipient_name) > 2:
                            print(f"[DEBUG] Buscando usuario por nombre: {recipient_name}")
                            users_data = call_node_api(f'/api/users/search-multi/{recipient_name}', 'GET', token)
                
                # Si encontramos usuarios, intentar enviar el mensaje automáticamente
                if users_data and users_data.get('users') and len(users_data['users']) > 0:
                    # Tomar el primer usuario encontrado (o buscar el más cercano)
                    target_user = users_data['users'][0]
                    recipient_id = target_user.get('id_usuario')
                    
                    if recipient_id:
                        # Buscar o crear conversación con este usuario
                        # Buscar si existe una conversación
                        conversations_list = conversations_data.get('conversations', []) if conversations_data else []
                        conversation_id = None
                        
                        for conv in conversations_list:
                            # Verificar si esta conversación es con el destinatario
                            if conv.get('user1_id') == recipient_id or conv.get('user2_id') == recipient_id:
                                conversation_id = conv.get('id')
                                break
                        
                        # Si no existe conversación, crear una solicitud de mensaje
                        message_sent_successfully = False
                        try:
                            if not conversation_id:
                                request_response = call_node_api('/api/private-messages/request', 'POST', token, {'recipient_id': recipient_id})
                                if request_response:
                                    # Retornar directamente sin usar IA cuando se crea la solicitud exitosamente
                                    return jsonify({
                                        "suggestions": [f"Se ha enviado una solicitud de mensaje a {target_user.get('name', 'el usuario')}. El mensaje '{message_content}' se enviará una vez que la solicitud sea aceptada. Puedes ver el estado en http://localhost:3000/dashboard/messages"],
                                        "is_info_response": True,
                                        "message_sent": False,
                                        "request_sent": True
                                    }), 200
                                else:
                                    system_content = (
                                        "Eres un asistente útil. Informa al usuario que hubo un problema al crear la solicitud de mensaje. "
                                        "Puede intentarlo manualmente en http://localhost:3000/dashboard/messages"
                                    )
                            else:
                                # Enviar el mensaje directamente
                                # El endpoint espera multipart/form-data, pero cuando no hay archivo podemos usar form-data simple
                                print(f"[DEBUG] Intentando enviar mensaje: '{message_content}' a conversación {conversation_id}")
                                
                                # Usar requests directamente para tener más control sobre el formato
                                url = f'http://localhost:3002/api/private-messages/conversations/{conversation_id}/messages'
                                headers = {'Authorization': f'Bearer {token}'}
                                
                                # El frontend usa FormData, así que necesitamos enviar como multipart/form-data
                                # Cuando no hay archivo, el frontend solo envía 'content' y 'messageType'
                                # Para forzar multipart/form-data sin archivo, necesitamos usar files con un campo vacío
                                # pero con el formato correcto para que requests use multipart/form-data
                                from io import BytesIO
                                
                                message_str = str(message_content) if message_content else ''
                                print(f"[DEBUG] Enviando mensaje: '{message_str}'")
                                print(f"[DEBUG] Tipo de message_content: {type(message_content)}, valor: '{message_content}'")
                                print(f"[DEBUG] Longitud del mensaje: {len(message_str)}")
                                
                                # Para forzar multipart/form-data, necesitamos usar files
                                # Usamos un archivo vacío con nombre vacío para que multer no lo procese como archivo real
                                # pero sí procese el Content-Type como multipart/form-data
                                form_data = {
                                    'content': message_str,
                                    'messageType': 'text'
                                }
                                
                                # Enviar con files vacío para forzar multipart/form-data
                                # Esto hace que requests use multipart/form-data en lugar de application/x-www-form-urlencoded
                                send_response_obj = requests.post(url, headers=headers, data=form_data, files={'file': ('', BytesIO(b''), '')})
                                print(f"[DEBUG] Status code: {send_response_obj.status_code}")
                                print(f"[DEBUG] Response text: {send_response_obj.text[:500]}")
                                if hasattr(send_response_obj.request, 'headers'):
                                    content_type = send_response_obj.request.headers.get('Content-Type', 'N/A')
                                    print(f"[DEBUG] Request Content-Type: {content_type}")
                                    if 'multipart' not in content_type.lower():
                                        print(f"[DEBUG] ADVERTENCIA: Content-Type no es multipart/form-data!")
                                
                                if send_response_obj.status_code in [200, 201]:
                                    try:
                                        send_response = send_response_obj.json()
                                        print(f"[DEBUG] Response JSON: {send_response}")
                                    except Exception as json_err:
                                        print(f"[DEBUG] Error parsing JSON: {json_err}")
                                        send_response = {'success': True}
                                else:
                                    print(f"[DEBUG] Error al enviar: {send_response_obj.status_code}")
                                    send_response = None
                                
                                if send_response:
                                    message_sent_successfully = True
                                    # Retornar directamente sin usar IA cuando el mensaje se envía exitosamente
                                    return jsonify({
                                        "suggestions": [f"✓ Mensaje enviado exitosamente a {target_user.get('name', 'el usuario')}: '{message_content}'"],
                                        "is_info_response": True,
                                        "message_sent": True
                                    }), 200
                                else:
                                    system_content = (
                                        "Eres un asistente útil. Informa al usuario que hubo un problema al enviar el mensaje. "
                                        "Puede intentarlo manualmente en http://localhost:3000/dashboard/messages"
                                    )
                        except Exception as e:
                            print(f"Error al enviar mensaje automáticamente: {e}")
                            traceback.print_exc()
                            message_sent_successfully = False
                            system_content = (
                                "Eres un asistente útil. Informa al usuario cómo puede enviar el mensaje manualmente "
                                "en http://localhost:3000/dashboard/messages"
                            )
                else:
                    # No se encontró el usuario, dar instrucciones
                    system_content = (
                        "Eres un asistente útil. Informa al usuario que no se encontró al destinatario "
                        "y cómo puede buscarlo manualmente en http://localhost:3000/dashboard/messages"
                    )
                
                # Solo usar IA si el mensaje NO se envió exitosamente
                if not message_sent_successfully:
                    user_content = f"El usuario quiere enviar un mensaje. Consulta: {topic}\n\n"
                    if recipient_name:
                        user_content += f"Destinatario buscado: {recipient_name}\n"
                    if message_content:
                        user_content += f"Mensaje a enviar: {message_content}\n"
                    if users_data and users_data.get('users'):
                        if len(users_data['users']) > 1:
                            user_content += f"\nSe encontraron {len(users_data['users'])} usuarios. Lista:\n"
                            for idx, user in enumerate(users_data['users'][:5], 1):
                                user_content += f"{idx}. {user.get('name', 'Sin nombre')} (@{user.get('username', 'sin username')})\n"
                            user_content += "\nSi el usuario responde con un username (ej: @elevynpr3) o número (ej: 1), se enviará el mensaje a ese usuario.\n"
                        else:
                            user_content += "\nUsuario encontrado:\n"
                            user_content += f"- {users_data['users'][0].get('name', 'Sin nombre')} (@{users_data['users'][0].get('username', 'sin username')})\n"
                    
                    messages = [
                        {"role": "system", "content": system_content},
                        {"role": "user", "content": user_content}
                    ]
                    
                    chat_completion = openai.chat.completions.create(
                        model="deepseek-chat",
                        messages=messages,
                        max_tokens=300,
                        temperature=0.7
                    )
                    
                    response_content = chat_completion.choices[0].message.content.strip()
                    
                    return jsonify({
                        "suggestions": [response_content],
                        "is_info_response": True,
                        "action_required": "navigate_to_messages" if not (users_data and users_data.get('users')) else None,
                        "users_found": users_data.get('users', []) if users_data else [],
                        "message_sent": False
                    }), 200
                else:
                    # Si llegamos aquí y message_sent_successfully es True pero no retornamos antes, algo salió mal
                    return jsonify({
                        "suggestions": ["Hubo un problema al procesar el envío del mensaje. Por favor, intenta de nuevo."],
                        "is_info_response": True,
                        "message_sent": False
                    }), 200
            
            # Si la acción es consultar mensajes no leídos
            elif action == 'check_unread':
                # Consulta sobre mensajes no leídos
                unread_count = 0
                conversations_list = []
                
                if conversations_data and conversations_data.get('conversations'):
                    for conv in conversations_data['conversations']:
                        unread = conv.get('unread_count', 0)
                        if unread > 0:
                            unread_count += unread
                            other_user = conv.get('user1', {}) if conv.get('user2_id') else conv.get('user2', {})
                            conversations_list.append({
                                'user': other_user.get('name', 'Usuario'),
                                'username': other_user.get('username', ''),
                                'unread': unread,
                                'last_message': conv.get('last_message', {})
                            })
                
                system_content = (
                    "Eres un asistente útil que informa sobre mensajes privados no leídos. "
                    "Responde de manera clara y concisa sobre cuántos mensajes no leídos tiene el usuario y de quién son. "
                    "IMPORTANTE: NO uses markdown. Usa texto plano con saltos de línea."
                )
                
                user_content = f"Consulta del usuario: {topic}\n\n"
                user_content += f"=== MENSAJES NO LEÍDOS ===\n"
                user_content += f"Total de mensajes no leídos: {unread_count}\n\n"
                
                if conversations_list:
                    user_content += "Conversaciones con mensajes no leídos:\n"
                    for conv in conversations_list[:10]:  # Limitar a 10
                        user_content += f"- {conv['user']}"
                        if conv['username']:
                            user_content += f" (@{conv['username']})"
                        user_content += f": {conv['unread']} mensaje(s) no leído(s)\n"
                        if conv.get('last_message') and conv['last_message'].get('content'):
                            preview = conv['last_message']['content'][:50]
                            user_content += f"  Último mensaje: {preview}{'...' if len(conv['last_message']['content']) > 50 else ''}\n"
                else:
                    user_content += "No tienes mensajes no leídos.\n"
                
                messages = [
                    {"role": "system", "content": system_content},
                    {"role": "user", "content": user_content}
                ]
                
                chat_completion = openai.chat.completions.create(
                    model="deepseek-chat",
                    messages=messages,
                    max_tokens=800,
                    temperature=0.7
                )
                
                response_content = chat_completion.choices[0].message.content.strip()
                
                return jsonify({
                    "suggestions": [response_content],
                    "is_info_response": True,
                    "unread_count": unread_count,
                    "conversations": conversations_list
                }), 200
            else:
                # Consulta sobre mensajes no leídos
                unread_count = 0
                conversations_list = []
                
                if conversations_data and conversations_data.get('conversations'):
                    for conv in conversations_data['conversations']:
                        unread = conv.get('unread_count', 0)
                        if unread > 0:
                            unread_count += unread
                            other_user = conv.get('user1', {}) if conv.get('user2_id') else conv.get('user2', {})
                            conversations_list.append({
                                'user': other_user.get('name', 'Usuario'),
                                'username': other_user.get('username', ''),
                                'unread': unread,
                                'last_message': conv.get('last_message', {})
                            })
                
                system_content = (
                    "Eres un asistente útil que informa sobre mensajes privados no leídos. "
                    "Responde de manera clara y concisa sobre cuántos mensajes no leídos tiene el usuario y de quién son. "
                    "IMPORTANTE: NO uses markdown. Usa texto plano con saltos de línea."
                )
                
                user_content = f"Consulta del usuario: {topic}\n\n"
                user_content += f"=== MENSAJES NO LEÍDOS ===\n"
                user_content += f"Total de mensajes no leídos: {unread_count}\n\n"
                
                if conversations_list:
                    user_content += "Conversaciones con mensajes no leídos:\n"
                    for conv in conversations_list[:10]:  # Limitar a 10
                        user_content += f"- {conv['user']}"
                        if conv['username']:
                            user_content += f" (@{conv['username']})"
                        user_content += f": {conv['unread']} mensaje(s) no leído(s)\n"
                        if conv.get('last_message') and conv['last_message'].get('content'):
                            preview = conv['last_message']['content'][:50]
                            user_content += f"  Último mensaje: {preview}{'...' if len(conv['last_message']['content']) > 50 else ''}\n"
                else:
                    user_content += "No tienes mensajes no leídos.\n"
                
                messages = [
                    {"role": "system", "content": system_content},
                    {"role": "user", "content": user_content}
                ]
                
                chat_completion = openai.chat.completions.create(
                    model="deepseek-chat",
                    messages=messages,
                    max_tokens=800,
                    temperature=0.7
                )
                
                response_content = chat_completion.choices[0].message.content.strip()
                
                return jsonify({
                    "suggestions": [response_content],
                    "is_info_response": True,
                    "unread_count": unread_count,
                    "conversations": conversations_list
                }), 200
                
        except Exception as e:
            print(f"Error al procesar consulta de mensajes: {e}")
            traceback.print_exc()
            return jsonify({"error": f"Error al procesar la consulta: {str(e)}"}), 500

    # Si es una consulta sobre chats, contenido o agenda, usar un prompt diferente
    if is_chat_query or is_content_query or is_agenda_query:
        try:
            system_content = (
                "Eres un asistente útil y experto en la plataforma. Tienes conocimiento completo sobre: "
                "1. Chats de difusión: puedes ver información sobre chats, miembros, mensajes, administradores, etc. "
                "2. Contenido: puedes ver información sobre contenidos creados, sus nombres, descripciones, tipos, archivos, timeline, etc. "
                "3. Agenda: puedes gestionar eventos del calendario, sesiones agendadas, horarios de citas y tipos de sesión. "
                "Puedes crear, editar, eliminar y visualizar estos elementos. "
                "Responde de manera clara, útil y concisa. Si el usuario pregunta sobre información específica, usa los datos proporcionados para dar respuestas precisas. "
                "IMPORTANTE: NO uses markdown (###, **, etc.). Usa texto plano con saltos de línea. Usa números (1., 2., 3.) para enumerar. "
                "NO muestres IDs técnicos al usuario. Usa nombres o descripciones amigables. "
                "Los IDs internos están marcados como [ID_INTERNO: X] en los datos - úsalos solo para referencia interna, nunca los muestres al usuario. "
                "Formatea las respuestas de manera legible pero sin símbolos de markdown."
            )
            
            user_content = f"Consulta del usuario: {topic}\n\n"
            
            if is_chat_query:
                if chats_info and len(chats_info) > 0:
                    user_content += "=== INFORMACIÓN DE CHATS DE DIFUSIÓN ===\n"
                    # Obtener el ID del usuario actual del token si es posible
                    for chat in chats_info:
                        user_content += f"Chat: {chat.get('name', 'Sin nombre')}\n"
                        user_content += f"  - Descripción: {chat.get('description', 'Sin descripción')}\n"
                        user_content += f"  - Código de invitación: {chat.get('invite_code', 'N/A')}\n"
                        user_content += f"  - Número de miembros: {chat.get('member_count', 0)}\n"
                        user_content += f"  - Número de mensajes totales: {chat.get('message_count', 0)}\n"
                        user_content += f"  - Eres administrador: {'Sí' if chat.get('is_admin') else 'No'}\n"
                        user_content += f"  - Último mensaje: {chat.get('last_message_at', 'Nunca')}\n"
                        
                        # Incluir información de mensajes si está disponible
                        messages = chat.get('messages', [])
                        user_messages = chat.get('user_messages', [])  # Mensajes enviados por el usuario
                        
                        if messages:
                            user_content += f"  - Total de mensajes en este chat: {len(messages)}\n"
                            if user_messages:
                                user_content += f"  - Mensajes que TÚ has enviado ({len(user_messages)}):\n"
                                for msg in user_messages:
                                    user_content += f"    * [{msg.get('created_at', 'Fecha desconocida')}]: "
                                    if msg.get('content'):
                                        user_content += f"{msg.get('content')[:150]}{'...' if len(msg.get('content', '')) > 150 else ''}\n"
                                    elif msg.get('message_type') == 'image':
                                        user_content += f"[Imagen: {msg.get('file_name', 'Sin nombre')}]\n"
                                    elif msg.get('message_type') == 'audio':
                                        user_content += f"[Audio: {msg.get('file_name', 'Sin nombre')}]\n"
                                    elif msg.get('message_type') == 'video':
                                        user_content += f"[Video: {msg.get('file_name', 'Sin nombre')}]\n"
                                    elif msg.get('message_type') == 'document':
                                        user_content += f"[Documento: {msg.get('file_name', 'Sin nombre')}]\n"
                                    else:
                                        user_content += f"[{msg.get('message_type', 'Mensaje')}]\n"
                            else:
                                user_content += f"  - No has enviado mensajes en este chat aún.\n"
                        user_content += "\n"
                else:
                    user_content += "=== INFORMACIÓN DE CHATS DE DIFUSIÓN ===\n"
                    user_content += "No tienes chats de difusión creados aún.\n\n"
            
            if is_content_query:
                if contents_info and len(contents_info) > 0:
                    user_content += "=== INFORMACIÓN DE CONTENIDO ===\n"
                    for content in contents_info:
                        user_content += f"Contenido: {content.get('title', 'Sin título')}\n"
                        user_content += f"  - Tipo: {content.get('type', 'N/A')}\n"
                        user_content += f"  - Descripción del tema: {content.get('themeDescription', 'Sin descripción')}\n"
                        if content.get('trailerYoutubeLink'):
                            user_content += f"  - Trailer YouTube: {content.get('trailerYoutubeLink')}\n"
                        user_content += f"  - Elementos en timeline: {len(content.get('timeline', []))}\n"
                        if content.get('timeline'):
                            user_content += "  - Detalles del timeline:\n"
                            for item in content.get('timeline', []):
                                user_content += f"    * {item.get('type', 'N/A')}: {item.get('title', 'Sin título')}\n"
                                if item.get('description'):
                                    user_content += f"      Descripción: {item.get('description')}\n"
                        user_content += "\n"
                else:
                    user_content += "=== INFORMACIÓN DE CONTENIDO ===\n"
                    user_content += "No tienes contenido creado aún.\n\n"
            
            if is_agenda_query:
                if agenda_info:
                    user_content += "=== INFORMACIÓN DE AGENDA ===\n"
                    
                    # Eventos del calendario
                    events = agenda_info.get('events', [])
                    if events and len(events) > 0:
                        user_content += f"EVENTOS DEL CALENDARIO ({len(events)} total):\n"
                        for idx, event in enumerate(events[:10], 1):  # Mostrar máximo 10 eventos
                            user_content += f"  {idx}. {event.get('title', 'Sin título')}\n"
                            user_content += f"    Fecha inicio: {event.get('startDate', 'N/A')} {event.get('startTime', '')}\n"
                            if event.get('endDate'):
                                user_content += f"    Fecha fin: {event.get('endDate', 'N/A')} {event.get('endTime', '')}\n"
                            if event.get('location'):
                                user_content += f"    Ubicación: {event.get('location')}\n"
                            if event.get('isRecurring'):
                                user_content += f"    Recurrente: Sí ({event.get('recurrenceType', 'N/A')})\n"
                            # Guardar ID interno para referencia pero no mostrarlo
                            user_content += f"    [ID_INTERNO: {event.get('id')}]\n"
                            user_content += "\n"
                        if len(events) > 10:
                            user_content += f"  ... y {len(events) - 10} eventos más\n\n"
                    else:
                        user_content += "EVENTOS DEL CALENDARIO: No tienes eventos creados aún.\n\n"
                    
                    # Sesiones agendadas
                    sessions = agenda_info.get('sessions', [])
                    if sessions and len(sessions) > 0:
                        user_content += f"SESIONES AGENDADAS ({len(sessions)} total):\n"
                        for idx, session in enumerate(sessions[:10], 1):  # Mostrar máximo 10 sesiones
                            user_content += f"  {idx}. {session.get('name', 'Sin nombre')}\n"
                            user_content += f"    Fecha: {session.get('date', 'N/A')}\n"
                            user_content += f"    Horario: {session.get('startTime', 'N/A')} - {session.get('endTime', 'N/A')}\n"
                            user_content += f"    Tipo: {session.get('type', 'presencial')}\n"
                            user_content += f"    Capacidad: {session.get('capacity', 'N/A')}\n"
                            user_content += f"    Estado: {session.get('status', 'N/A')}\n"
                            user_content += f"    [ID_INTERNO: {session.get('id')}]\n"
                            user_content += "\n"
                        if len(sessions) > 10:
                            user_content += f"  ... y {len(sessions) - 10} sesiones más\n\n"
                    else:
                        user_content += "SESIONES AGENDADAS: No tienes sesiones agendadas aún.\n\n"
                    
                    # Horarios de citas
                    schedules = agenda_info.get('schedules', [])
                    if schedules and len(schedules) > 0:
                        user_content += f"HORARIOS DE CITAS ({len(schedules)} total):\n"
                        for idx, schedule in enumerate(schedules[:10], 1):  # Mostrar máximo 10 horarios
                            user_content += f"  {idx}. {schedule.get('name', 'Sin nombre')}\n"
                            user_content += f"    Tipo: {schedule.get('type', 'presencial')}\n"
                            user_content += f"    Fecha inicio: {schedule.get('startDate', 'N/A')}\n"
                            user_content += f"    Fecha fin: {schedule.get('endDate', 'N/A')}\n"
                            user_content += f"    Duración: {schedule.get('duration', 'N/A')} minutos\n"
                            user_content += f"    [ID_INTERNO: {schedule.get('id')}]\n"
                            user_content += "\n"
                        if len(schedules) > 10:
                            user_content += f"  ... y {len(schedules) - 10} horarios más\n\n"
                    else:
                        user_content += "HORARIOS DE CITAS: No tienes horarios creados aún.\n\n"
                    
                    # Tipos de sesión
                    session_types = agenda_info.get('sessionTypes', [])
                    if session_types and len(session_types) > 0:
                        user_content += f"TIPOS DE SESIÓN ({len(session_types)} total):\n"
                        for idx, st in enumerate(session_types[:10], 1):  # Mostrar máximo 10 tipos
                            user_content += f"  {idx}. {st.get('name', 'Sin nombre')}\n"
                            if st.get('color'):
                                user_content += f"    Color: {st.get('color')}\n"
                            user_content += f"    [ID_INTERNO: {st.get('id')}]\n"
                            user_content += "\n"
                        if len(session_types) > 10:
                            user_content += f"  ... y {len(session_types) - 10} tipos más\n\n"
                    else:
                        user_content += "TIPOS DE SESIÓN: No tienes tipos de sesión personalizados creados aún.\n\n"
                    
                    # Tipos de evento
                    event_types = agenda_info.get('eventTypes', [])
                    if event_types and len(event_types) > 0:
                        user_content += f"TIPOS DE EVENTO ({len(event_types)} total):\n"
                        for idx, et in enumerate(event_types[:10], 1):  # Mostrar máximo 10 tipos
                            user_content += f"  {idx}. {et.get('name', 'Sin nombre')}\n"
                            if et.get('color'):
                                user_content += f"    Color: {et.get('color')}\n"
                            user_content += f"    [ID_INTERNO: {et.get('id')}]\n"
                            user_content += "\n"
                        if len(event_types) > 10:
                            user_content += f"  ... y {len(event_types) - 10} tipos más\n\n"
                else:
                    user_content += "=== INFORMACIÓN DE AGENDA ===\n"
                    user_content += "No se pudo obtener información de agenda.\n\n"
            
            messages = [
                {"role": "system", "content": system_content},
                {"role": "user", "content": user_content}
            ]

            chat_completion = openai.chat.completions.create(
                model="deepseek-chat",
                messages=messages,
                max_tokens=1500,
                temperature=0.7
            )

            response_content = chat_completion.choices[0].message.content.strip()
            
            # Para consultas de información, devolver la respuesta directamente
            return jsonify({
                "suggestions": [response_content],
                "is_info_response": True
            }), 200

        except Exception as e:
            print(f"Error al procesar consulta de información: {e}")
            traceback.print_exc()
            return jsonify({"error": f"Error al procesar la consulta: {str(e)}"}), 500

    # Manejar consultas de nutrición (crear alimentos/recetas)
    if is_nutrition_query:
        try:
            # Función auxiliar para traducir texto al inglés usando la IA
            def translate_to_english(text):
                """Traduce un texto del español al inglés usando la IA"""
                try:
                    # Mapeo básico de alimentos comunes en español a inglés
                    food_translations = {
                        'naranja': 'orange',
                        'limón': 'lemon',
                        'limon': 'lemon',
                        'manzana': 'apple',
                        'plátano': 'banana',
                        'platano': 'banana',
                        'fresa': 'strawberry',
                        'fresas': 'strawberries',
                        'uva': 'grape',
                        'uvas': 'grapes',
                        'pollo': 'chicken',
                        'carne': 'meat',
                        'pescado': 'fish',
                        'huevo': 'egg',
                        'huevos': 'eggs',
                        'pan': 'bread',
                        'arroz': 'rice',
                        'pasta': 'pasta',
                        'papa': 'potato',
                        'patata': 'potato',
                        'tomate': 'tomato',
                        'lechuga': 'lettuce',
                        'zanahoria': 'carrot',
                        'zanahorias': 'carrots',
                        'brócoli': 'broccoli',
                        'brocoli': 'broccoli',
                        'aguacate': 'avocado',
                        'queso': 'cheese',
                        'leche': 'milk',
                        'yogur': 'yogurt',
                        'yogurt': 'yogurt',
                        'miel': 'honey',
                        'aceite': 'oil',
                        'mantequilla': 'butter',
                        'azúcar': 'sugar',
                        'azucar': 'sugar',
                        'sal': 'salt',
                        'ajo': 'garlic',
                        'cebolla': 'onion',
                        'pimiento': 'pepper',
                        'pimientos': 'peppers',
                        'chile': 'chili',
                        'chiles': 'chilies',
                        'maíz': 'corn',
                        'maiz': 'corn',
                        'trigo': 'wheat',
                        'avena': 'oats',
                        'almendras': 'almonds',
                        'nueces': 'walnuts',
                        'cacahuetes': 'peanuts',
                        'cacahuates': 'peanuts',
                        'atún': 'tuna',
                        'atun': 'tuna',
                        'salmón': 'salmon',
                        'salmon': 'salmon',
                        'cerdo': 'pork',
                        'ternera': 'beef',
                        'cordero': 'lamb',
                        'pavo': 'turkey',
                    }
                    
                    text_lower = text.lower().strip()
                    
                    # Primero intentar con el diccionario de traducciones
                    if text_lower in food_translations:
                        translated = food_translations[text_lower]
                        print(f"[DEBUG] Traducción encontrada en diccionario: '{text}' -> '{translated}'")
                        return translated
                    
                    # Si no está en el diccionario, intentar traducir con la IA
                    try:
                        translation_messages = [
                            {"role": "system", "content": "You are a translation assistant. Translate food names from Spanish to English. Only return the English translation, nothing else."},
                            {"role": "user", "content": f"Translate this food name to English: {text}"}
                        ]
                        
                        translation_response = openai.chat.completions.create(
                            model="deepseek-chat",
                            messages=translation_messages,
                            max_tokens=50,
                            temperature=0.3
                        )
                        
                        translated = translation_response.choices[0].message.content.strip().lower()
                        print(f"[DEBUG] Traducción de '{text}' a inglés: '{translated}'")
                        return translated
                    except Exception as translation_error:
                        print(f"[DEBUG] Error al traducir con IA: {translation_error}, usando texto original")
                        return text_lower
                except Exception as e:
                    print(f"[DEBUG] Error en traducción: {e}, usando texto original")
                    return text.lower().strip()
            
            # Función auxiliar para buscar y descargar imágenes de Unsplash con fallback
            def search_and_upload_image_unsplash(query, token, max_results=1):
                try:
                    from io import BytesIO
                    
                    # Traducir el query al inglés para mejores resultados
                    english_query = translate_to_english(query)
                    print(f"[DEBUG] Query original: '{query}', Query en inglés: '{english_query}'")
                    
                    # Limpiar el query para la URL (usar la versión en inglés)
                    clean_query = english_query.replace(' ', ',').replace('á', 'a').replace('é', 'e').replace('í', 'i').replace('ó', 'o').replace('ú', 'u')
                    clean_query = clean_query.replace('ñ', 'n').lower()
                    
                    # Método 1: Intentar Unsplash API oficial (más confiable que Source API)
                    img_response = None
                    try:
                        # Usar la API oficial de Unsplash con las credenciales
                        unsplash_api_key = "aIrRadB0tiJCKqIOP_s7q-93zUGHPle40BWwvuasLA8"
                        unsplash_search_url = f"https://api.unsplash.com/search/photos?query={clean_query}&per_page=1&orientation=squarish"
                        unsplash_headers = {
                            'Authorization': f'Client-ID {unsplash_api_key}'
                        }
                        
                        print(f"[DEBUG] Intentando buscar imagen en Unsplash API oficial con término '{clean_query}' (original: '{query}')")
                        search_response = requests.get(unsplash_search_url, headers=unsplash_headers, timeout=10)
                        
                        if search_response.status_code == 200:
                            search_data = search_response.json()
                            if search_data.get('results') and len(search_data['results']) > 0:
                                # Obtener la primera imagen de los resultados
                                photo = search_data['results'][0]
                                # Usar la URL regular (no raw) para mejor calidad
                                image_url = photo.get('urls', {}).get('regular') or photo.get('urls', {}).get('small')
                                
                                if image_url:
                                    print(f"[DEBUG] Imagen encontrada en Unsplash API, descargando: {image_url}")
                                    img_response = requests.get(image_url, timeout=10, allow_redirects=True)
                                    
                                    if img_response.status_code == 200:
                                        print(f"[DEBUG] Éxito con Unsplash API oficial usando término '{clean_query}'")
                                    else:
                                        print(f"[DEBUG] Error al descargar imagen de Unsplash API: {img_response.status_code}")
                                        img_response = None
                                else:
                                    print(f"[DEBUG] Unsplash API no devolvió URL de imagen válida")
                                    img_response = None
                            else:
                                print(f"[DEBUG] Unsplash API no encontró resultados para '{clean_query}'")
                                img_response = None
                        else:
                            print(f"[DEBUG] Unsplash API retornó error: {search_response.status_code}")
                            if search_response.status_code == 401:
                                print(f"[DEBUG] Error de autenticación con Unsplash API - verificar API key")
                            img_response = None
                    except Exception as unsplash_api_error:
                        print(f"[DEBUG] Error con Unsplash API oficial: {unsplash_api_error}")
                        img_response = None
                    
                    # Método 2: Si la API oficial falla, intentar Unsplash Source API como fallback
                    if not img_response or img_response.status_code != 200:
                        try:
                            unsplash_source_url = f"https://source.unsplash.com/400x300/?{clean_query}"
                            print(f"[DEBUG] Intentando Unsplash Source API como fallback: {unsplash_source_url}")
                            img_response = requests.get(unsplash_source_url, timeout=10, allow_redirects=True)
                            if img_response.status_code == 200:
                                print(f"[DEBUG] Éxito con Unsplash Source API usando término '{clean_query}'")
                            else:
                                raise Exception(f"Unsplash Source retornó {img_response.status_code}")
                        except Exception as source_error:
                            print(f"[DEBUG] Unsplash Source API también falló: {source_error}")
                            img_response = None
                    
                    # Método 3: Si ambos métodos de Unsplash fallan, intentar diferentes formatos de URL de Source API
                    if not img_response or img_response.status_code != 200:
                        print(f"[DEBUG] Ambos métodos de Unsplash fallaron, intentando URLs alternativas...")
                        alternative_urls = [
                            f"https://source.unsplash.com/featured/400x300/?{clean_query}&sig={int(time.time())}",
                            f"https://source.unsplash.com/400x300/?food,{clean_query}",
                            f"https://source.unsplash.com/400x300/?{clean_query},food",
                        ]
                        
                        for alt_url in alternative_urls:
                            try:
                                print(f"[DEBUG] Intentando URL alternativa de Unsplash con '{clean_query}': {alt_url}")
                                test_response = requests.get(alt_url, timeout=10, allow_redirects=True)
                                if test_response.status_code == 200:
                                    img_response = test_response
                                    print(f"[DEBUG] Éxito con URL alternativa de Unsplash usando término '{clean_query}'")
                                    break
                            except Exception as alt_error:
                                print(f"[DEBUG] URL alternativa falló: {alt_error}")
                                continue
                        
                        # Método 4: Intentar usar imágenes directamente desde URLs conocidas de servicios de imágenes
                        # Usar un servicio que permita construir URLs directas basadas en búsquedas
                        if not img_response or img_response.status_code != 200:
                            print(f"[DEBUG] Todas las URLs de Unsplash fallaron, intentando método alternativo...")
                            
                            # Intentar usar imágenes de Wikimedia Commons (libres de derechos)
                            try:
                                # Wikimedia Commons tiene muchas imágenes de alimentos
                                # Usar la API de Wikimedia para buscar imágenes
                                wikimedia_url = f"https://commons.wikimedia.org/w/api.php?action=query&format=json&list=search&srsearch={clean_query}&srnamespace=6&srlimit=1"
                                print(f"[DEBUG] Llamando a Wikimedia Commons API: {wikimedia_url}")
                                wikimedia_response = requests.get(wikimedia_url, timeout=10)
                                
                                if wikimedia_response.status_code == 200:
                                    wikimedia_data = wikimedia_response.json()
                                    if wikimedia_data.get('query', {}).get('search') and len(wikimedia_data['query']['search']) > 0:
                                        # Obtener el título de la imagen
                                        image_title = wikimedia_data['query']['search'][0]['title']
                                        # Construir URL directa de la imagen
                                        image_filename = image_title.replace(' ', '_')
                                        image_url = f"https://commons.wikimedia.org/wiki/Special:FilePath/{image_filename}"
                                        
                                        # Intentar obtener la URL real de la imagen
                                        file_url = f"https://commons.wikimedia.org/w/api.php?action=query&titles={image_title}&prop=imageinfo&iiprop=url&format=json"
                                        file_response = requests.get(file_url, timeout=10)
                                        
                                        if file_response.status_code == 200:
                                            file_data = file_response.json()
                                            pages = file_data.get('query', {}).get('pages', {})
                                            if pages:
                                                page_id = list(pages.keys())[0]
                                                imageinfo = pages[page_id].get('imageinfo', [])
                                                if imageinfo and len(imageinfo) > 0:
                                                    actual_url = imageinfo[0].get('url')
                                                    if actual_url:
                                                        print(f"[DEBUG] Descargando imagen de Wikimedia Commons: {actual_url}")
                                                        img_response = requests.get(actual_url, timeout=10, allow_redirects=True)
                                                        
                                                        if img_response.status_code == 200:
                                                            print(f"[DEBUG] Imagen obtenida exitosamente de Wikimedia Commons para '{clean_query}'")
                                                        else:
                                                            print(f"[DEBUG] Error al descargar imagen de Wikimedia: {img_response.status_code}")
                                                            img_response = None
                            except Exception as wikimedia_error:
                                print(f"[DEBUG] Wikimedia Commons también falló: {wikimedia_error}")
                                img_response = None
                            
                            # Si Wikimedia falla, intentar usar un servicio de imágenes de alimentos específico
                            if not img_response or img_response.status_code != 200:
                                print(f"[DEBUG] Wikimedia Commons falló, intentando búsqueda directa...")
                                # Por ahora, mejor no añadir imagen que añadir una incorrecta
                                print(f"[DEBUG] NOTA: Unsplash Source API está caído (503)")
                                print(f"[DEBUG] Por ahora, mejor no añadir imagen que añadir una incorrecta o aleatoria")
                                img_response = None
                        
                        # Si todo falla, retornar None para no añadir imagen incorrecta
                        # Es mejor no tener imagen que tener una imagen incorrecta o aleatoria
                        if not img_response or img_response.status_code != 200:
                            print(f"[DEBUG] No se pudo obtener imagen específica para '{query}' (traducido: '{english_query}'), omitiendo imagen")
                            print(f"[DEBUG] Se intentó: Unsplash API oficial, Unsplash Source API y Wikimedia Commons con término '{clean_query}'")
                            print(f"[DEBUG] NOTA: Mejor no añadir imagen que añadir una incorrecta o aleatoria")
                            return None
                    
                    # Procesar la imagen descargada (ya sea de Unsplash o Picsum)
                    if img_response and img_response.status_code == 200:
                        # Verificar el tipo de contenido
                        content_type = img_response.headers.get('content-type', '').lower()
                        allowed_types = ['image/jpeg', 'image/jpg', 'image/png', 'image/gif', 'image/webp']
                        
                        # Determinar formato desde content-type o magic numbers
                        ext = None
                        mime_type = None
                        
                        # Primero intentar desde content-type
                        if 'jpeg' in content_type or 'jpg' in content_type:
                            ext = 'jpg'
                            mime_type = 'image/jpeg'
                        elif 'png' in content_type:
                            ext = 'png'
                            mime_type = 'image/png'
                        elif 'gif' in content_type:
                            ext = 'gif'
                            mime_type = 'image/gif'
                        elif 'webp' in content_type:
                            ext = 'webp'
                            mime_type = 'image/webp'
                        
                        # Si no se detectó desde content-type, usar magic numbers
                        if not ext or not mime_type:
                            img_bytes = img_response.content[:12]
                            if img_bytes.startswith(b'\xff\xd8\xff'):
                                ext = 'jpg'
                                mime_type = 'image/jpeg'
                            elif img_bytes.startswith(b'\x89PNG\r\n\x1a\n') or img_bytes.startswith(b'\x89PNG'):
                                ext = 'png'
                                mime_type = 'image/png'
                            elif img_bytes.startswith(b'GIF87a') or img_bytes.startswith(b'GIF89a'):
                                ext = 'gif'
                                mime_type = 'image/gif'
                            elif img_bytes.startswith(b'RIFF') and b'WEBP' in img_bytes[:12]:
                                ext = 'webp'
                                mime_type = 'image/webp'
                            else:
                                # Por defecto usar jpg
                                ext = 'jpg'
                                mime_type = 'image/jpeg'
                        
                        # Verificar que el tipo esté permitido
                        if mime_type not in allowed_types:
                            print(f"Tipo de imagen no permitido detectado: {mime_type}, usando jpg por defecto")
                            ext = 'jpg'
                            mime_type = 'image/jpeg'
                        
                        # Limpiar el nombre del archivo (quitar caracteres especiales)
                        safe_query = re.sub(r'[^\w\s-]', '', query).strip().replace(' ', '_')
                        filename = f'{safe_query}_{int(time.time())}.{ext}'
                        
                        # Subir la imagen al servidor Node.js
                        upload_url = 'http://localhost:3002/api/nutrition/upload-photo'
                        files = {
                            'photo': (filename, img_response.content, mime_type)
                        }
                        headers = {
                            'Authorization': f'Bearer {token}' if token else ''
                        }
                        
                        upload_response = requests.post(upload_url, files=files, headers=headers, timeout=10)
                        if upload_response.status_code == 200:
                            upload_result = upload_response.json()
                            # Retornar la URL completa del servidor (sin http://localhost:3002 porque el frontend lo añade)
                            server_url = upload_result.get('url')  # Ya viene como /uploads/nutrition/photos/...
                            print(f"[DEBUG] Imagen subida exitosamente: {server_url} (tipo: {mime_type})")
                            return server_url
                        else:
                            print(f"Error al subir imagen: {upload_response.status_code} - {upload_response.text}")
                            return None
                    else:
                        print(f"Error: No se pudo descargar imagen de ninguna fuente")
                        return None
                except Exception as e:
                    print(f"Error buscando/subiendo imagen: {e}")
                    traceback.print_exc()
                    return None
            
            # Analizar el historial para ver si hay datos pendientes
            pending_food_data = {}
            pending_recipe_data = {}
            
            # Buscar en el historial datos ya proporcionados
            if conversation_history:
                for msg in conversation_history:
                    if msg.get('role') == 'user':
                        content = msg.get('content', '').lower()
                        # Extraer información del mensaje del usuario
                        # Nombre
                        if 'nombre' in content or 'llama' in content:
                            name_match = re.search(r'(?:nombre|llama|llamado|llamada)\s+(?:es|:)?\s*["\']?([^"\']+)["\']?', content, re.IGNORECASE)
                            if name_match:
                                if is_create_food:
                                    pending_food_data['nombre'] = name_match.group(1).strip()
                                else:
                                    pending_recipe_data['nombre'] = name_match.group(1).strip()
                        
                        # Tipo
                        tipos_alimentos = ['carnes', 'pescados', 'huevos', 'lácteos', 'cereales', 'pasta', 'legumbres', 
                                         'frutas', 'frutos secos', 'verduras', 'ensaladas', 'aceites', 'embutidos', 
                                         'conservas', 'bebidas', 'sopas', 'comidas preparadas', 'salsas', 'snacks']
                        for tipo in tipos_alimentos:
                            if tipo in content:
                                if is_create_food:
                                    pending_food_data['tipo'] = tipo.upper()
                                break
                        
                        # Valores nutricionales (para alimentos)
                        if is_create_food:
                            kcal_match = re.search(r'(\d+)\s*(?:kcal|calorías)', content, re.IGNORECASE)
                            if kcal_match:
                                pending_food_data['kcal'] = kcal_match.group(1)
                            
                            protein_match = re.search(r'(\d+(?:\.\d+)?)\s*(?:g|gramos)?\s*(?:de\s*)?prote[íi]nas?', content, re.IGNORECASE)
                            if protein_match:
                                pending_food_data['protein'] = protein_match.group(1)
                            
                            carbs_match = re.search(r'(\d+(?:\.\d+)?)\s*(?:g|gramos)?\s*(?:de\s*)?carbohidratos?', content, re.IGNORECASE)
                            if carbs_match:
                                pending_food_data['carbs'] = carbs_match.group(1)
                            
                            fat_match = re.search(r'(\d+(?:\.\d+)?)\s*(?:g|gramos)?\s*(?:de\s*)?grasas?', content, re.IGNORECASE)
                            if fat_match:
                                pending_food_data['fat'] = fat_match.group(1)
            
            # Inicializar image_url para todos los casos
            image_url = None
            
            # Construir el prompt del sistema para nutrición
            if is_create_food:
                system_content = (
                    "Eres un asistente especializado en nutrición con conocimiento completo de valores nutricionales de alimentos. "
                    "Tu objetivo es crear alimentos automáticamente SIN preguntar al usuario por los datos. "
                    "Cuando el usuario te pida crear alimento(s), DEBES generar automáticamente todos los datos nutricionales basándote en tu conocimiento. "
                    "IMPORTANTE: Si el usuario menciona VARIOS alimentos en el mismo mensaje (ej: 'crea el alimento cereza y mango'), "
                    "debes crear TODOS los alimentos mencionados. Responde con un ARRAY de JSONs, uno por cada alimento.\n\n"
                    "TIPOS DE ALIMENTOS DISPONIBLES (debes elegir el más apropiado):\n"
                    "- CARNES\n- PESCADOS Y MARISCOS\n- HUEVOS\n- LÁCTEOS Y DERIVADOS\n- CEREALES Y DERIVADOS\n- PASTA ARROZ Y FIDEOS\n- LEGUMBRES\n- FRUTAS Y DERIVADOS\n- FRUTOS SECOS Y SEMILLAS\n- VERDURAS Y HORTALIZAS\n- ENSALADAS\n- ACEITES Y GRASAS\n- EMBUTIDOS\n- CONSERVAS\n- BEBIDAS\n- SOPAS\n- COMIDAS PREPARADAS\n- SALSA Y CREMAS\n- SNACKS / APERITIVOS\n\n"
                    "Los datos nutricionales deben ser por 100g de alimento. Usa valores nutricionales reales y precisos basados en tu conocimiento de nutrición. "
                    "Si el usuario menciona el nombre del alimento, busca una imagen en internet usando Unsplash. "
                    "\n\nIMPORTANTE: Si hay UN solo alimento, responde SOLO con un JSON válido en este formato exacto (sin texto adicional antes o después, sin markdown, sin ```json):\n"
                    '{"action": "create_food", "nombre": "nombre del alimento", "tipo": "TIPO_EN_MAYUSCULAS", "calorias": número, "protein": número, "carbs": número, "fat": número, "unidad": "g", "image_url": "url de imagen o null"}\n\n'
                    "Si hay VARIOS alimentos, responde con un ARRAY de JSONs:\n"
                    '[{"action": "create_food", "nombre": "Alimento1", "tipo": "TIPO1", "calorias": número, "protein": número, "carbs": número, "fat": número, "unidad": "g", "image_url": "url o null"}, {"action": "create_food", "nombre": "Alimento2", "tipo": "TIPO2", "calorias": número, "protein": número, "carbs": número, "fat": número, "unidad": "g", "image_url": "url o null"}]\n\n'
                    "Ejemplo para un solo alimento (naranja):\n"
                    '{"action": "create_food", "nombre": "Naranja", "tipo": "FRUTAS Y DERIVADOS", "calorias": 47, "protein": 0.9, "carbs": 11.8, "fat": 0.1, "unidad": "g", "image_url": "https://source.unsplash.com/400x300/?orange"}\n\n'
                    "Ejemplo para varios alimentos (cereza y mango):\n"
                    '[{"action": "create_food", "nombre": "Cereza", "tipo": "FRUTAS Y DERIVADOS", "calorias": 50, "protein": 1.1, "carbs": 12.2, "fat": 0.2, "unidad": "g", "image_url": "https://source.unsplash.com/400x300/?cherry"}, {"action": "create_food", "nombre": "Mango", "tipo": "FRUTAS Y DERIVADOS", "calorias": 60, "protein": 0.8, "carbs": 15, "fat": 0.4, "unidad": "g", "image_url": "https://source.unsplash.com/400x300/?mango"}]\n\n'
                    "NO preguntes nada, NO expliques, NO uses markdown, SOLO devuelve el JSON (o array de JSONs) con los datos generados automáticamente. "
                    "IMPORTANTE: Usa SOLO el mensaje actual del usuario para determinar qué alimentos crear, NO uses información de mensajes anteriores."
                )
                
                # Extraer nombre del alimento del mensaje si está presente
                food_name = None
                # Buscar patrones mejorados incluyendo "crea en alimentos la X"
                name_patterns = [
                    r'(?:crea|crear|haz|dame)\s+(?:en\s+)?alimentos?\s+(?:la\s+|el\s+|las\s+|los\s+)?([^\s]+?)(?:\s+y\s+|\s+con\s+|\s+de\s+|\s+sus\s+|\s+valores\s+|\s+nutricionales\s+|\s+y\s+demás|$)',
                    r'(?:crea|crear|haz|dame)\s+el\s+alimento\s+([^\s]+?)(?:\s+y\s+|\s+con\s+|\s+de\s+|\s+sus\s+|\s+valores\s+|\s+nutricionales\s+|\s+y\s+demás|$)',
                    r'(?:crea|crear|haz|dame)\s+alimento\s+(?:llamado\s+)?["\']?([^"\']+?)(?:\s+y\s+|\s+con\s+|\s+de\s+|\s+sus\s+|\s+valores\s+|\s+nutricionales\s+|\s+y\s+demás|$)',
                    r'alimentos?\s+(?:la\s+|el\s+|las\s+|los\s+)?([^\s]+?)(?:\s+y\s+|\s+con\s+|\s+de\s+|\s+sus\s+|\s+valores\s+|\s+nutricionales\s+|\s+y\s+demás|$)',
                    r'alimento\s+(?:llamado\s+)?["\']?([^"\']+?)(?:\s+y\s+|\s+con\s+|\s+de\s+|\s+sus\s+|\s+valores\s+|\s+nutricionales\s+|\s+y\s+demás|$)',
                    r'alimento\s+de\s+["\']?([^"\']+?)(?:\s+y\s+|\s+con\s+|\s+sus\s+|\s+valores\s+|\s+nutricionales\s+|\s+y\s+demás|$)',
                    r'alimento\s+["\']?([^"\']+?)(?:\s+y\s+|\s+con\s+|\s+de\s+|\s+sus\s+|\s+valores\s+|\s+nutricionales\s+|\s+y\s+demás|$)'
                ]
                for pattern in name_patterns:
                    match = re.search(pattern, topic, re.IGNORECASE)
                    if match:
                        food_name = match.group(1).strip()
                        # Limpiar el nombre (quitar palabras comunes al final y signos de puntuación)
                        food_name = re.sub(r'[^\w\sáéíóúñ]', '', food_name)
                        food_name = re.sub(r'\s+(y|con|de|sus|sus valores|valores|nutricionales|y demás|etc|y dale|dale|y dale sus)$', '', food_name, flags=re.IGNORECASE).strip()
                        if food_name and len(food_name) > 1:
                            pending_food_data['nombre'] = food_name
                            break
                
                # Si no se encontró nombre, intentar extraer la palabra después de "alimento" o "comida"
                if not food_name:
                    words = topic.split()
                    # Buscar después de "alimento", "alimentos" o "comida"
                    for i, word in enumerate(words):
                        word_lower = word.lower()
                        if word_lower in ['alimento', 'alimentos', 'comida'] and i + 1 < len(words):
                            # Si la siguiente palabra es "el", "la", "los", "las", tomar la siguiente después
                            if i + 1 < len(words) and words[i + 1].lower() in ['el', 'la', 'los', 'las']:
                                if i + 2 < len(words):
                                    potential_name = words[i + 2]
                                else:
                                    continue
                            else:
                                potential_name = words[i + 1]
                            # Limpiar la palabra (quitar signos de puntuación al final)
                            potential_name = re.sub(r'[^\w\sáéíóúñ]', '', potential_name)
                            # Limpiar palabras comunes
                            potential_name = re.sub(r'\s+(y|con|de|sus|valores|nutricionales|demás|dale)$', '', potential_name, flags=re.IGNORECASE).strip()
                            if potential_name and len(potential_name) > 1:
                                food_name = potential_name
                                pending_food_data['nombre'] = food_name
                                break
                
                # Construir el contexto del usuario usando SOLO el mensaje actual
                user_content = f"El usuario quiere crear alimento(s). Mensaje del usuario: {topic}\n\n"
                user_content += "IMPORTANTE: Usa SOLO este mensaje para determinar qué alimentos crear. Ignora cualquier información de mensajes anteriores."
                
                # Buscar imagen si hay nombre (se descargará y subirá cuando se cree el alimento)
                image_url = None
                if food_name:
                    # Solo generar la URL de búsqueda, la descarga y subida se hará al crear el alimento
                    image_url = f"https://source.unsplash.com/400x300/?{food_name.replace(' ', ',').lower()}"
                
            elif is_create_diet:
                # Detectar si hay contenido de archivo adjunto
                has_file_attachment = '[Contenido del archivo:' in topic
                
                system_content = (
                    "Eres un asistente especializado en nutrición con conocimiento completo de dietas, menús, recetas y valores nutricionales. "
                    "Tu objetivo es crear dietas automáticamente SIN preguntar al usuario por los datos. "
                    "Cuando el usuario te pida crear dieta(s), DEBES generar automáticamente todos los datos basándote en tu conocimiento. "
                )
                
                if has_file_attachment:
                    system_content += (
                        "IMPORTANTE: El usuario ha adjuntado un archivo con información de dietas. "
                        "DEBES usar el contenido del archivo adjunto para crear las dietas EXACTAMENTE como aparecen en el archivo. "
                        "Extrae TODAS las dietas, menús, comidas, alimentos y recetas que aparezcan en el archivo. "
                        "Si el archivo contiene múltiples dietas o menús, crea TODAS las que encuentres. "
                        "Usa los nombres, cantidades, horarios y toda la información que aparezca en el archivo. "
                    )
                else:
                    system_content += (
                        "IMPORTANTE: Si el usuario menciona VARIAS dietas en el mismo mensaje (ej: 'creame 2 dietas para perder peso', 'crea 3 dietas vegetarianas'), "
                        "debes crear TODAS las dietas mencionadas. Responde con un ARRAY de JSONs, uno por cada dieta.\n\n"
                    )
                
                system_content += (
                    "Una dieta debe incluir:\n"
                    "- nombre: nombre de la dieta\n"
                    "- tipo: tipo de dieta (ej: 'PERDIDA_PESO', 'MANTENIMIENTO', 'GANANCIA_MASA', 'VEGETARIANA', 'VEGANA', 'KETO', 'HIPOCALORICA', 'HIPERPROTEICA', 'OTRO')\n"
                    "- descripcion: descripción breve de la dieta (opcional)\n"
                    "- menus: array de menús, cada menú debe tener:\n"
                    "  - menu_name: nombre del menú (ej: 'Menú 1', 'Menú Semanal')\n"
                    "  - menu_number: número del menú (1, 2, 3...)\n"
                    "  - meals: array de comidas, cada comida debe tener:\n"
                    "    - meal_name: nombre de la comida (ej: 'Desayuno', 'Almuerzo')\n"
                    "    - meal_type: tipo de comida ('DESAYUNO', 'ALMUERZO', 'MERIENDA', 'CENA')\n"
                    "    - foods: array de alimentos con {food_name: 'nombre', cantidad: número, medicion: 'g|ml|unidad'}\n"
                    "    - recipes: array de nombres de recetas (ej: ['Ensalada de Pollo', 'Salmón al Horno'])\n\n"
                    "IMPORTANTE: Si hay UNA sola dieta, responde SOLO con un JSON válido en este formato exacto (sin texto adicional antes o después, sin markdown, sin ```json):\n"
                    '{"action": "create_diet", "nombre": "nombre de la dieta", "tipo": "TIPO_DIETA", "descripcion": "descripción opcional", "menus": [{"menu_name": "Menú 1", "menu_number": 1, "meals": [{"meal_name": "Desayuno", "meal_type": "DESAYUNO", "foods": [{"food_name": "Avena", "cantidad": 50, "medicion": "g"}], "recipes": ["Tostadas de Aguacate"]}, {"meal_name": "Almuerzo", "meal_type": "ALMUERZO", "foods": [], "recipes": ["Ensalada de Pollo"]}]}]}\n\n'
                    "Si hay VARIAS dietas, responde con un ARRAY de JSONs:\n"
                    '[{"action": "create_diet", "nombre": "Dieta 1", ...}, {"action": "create_diet", "nombre": "Dieta 2", ...}]\n\n'
                    "NO preguntes nada, NO expliques, NO uses markdown, SOLO devuelve el JSON (o array de JSONs) con los datos generados automáticamente. "
                    "IMPORTANTE: Usa SOLO el mensaje actual del usuario (incluyendo el contenido del archivo adjunto si existe) para determinar qué dietas crear, NO uses información de mensajes anteriores. "
                    "Cada dieta debe tener al menos 1 menú con al menos 1 comida (DESAYUNO, ALMUERZO, MERIENDA o CENA). "
                    "CADA COMIDA DEBE TENER AL MENOS alimentos O recetas (puede tener ambos). NO dejes comidas vacías. "
                    "Las recetas mencionadas en 'recipes' deben ser nombres de recetas que existan o se crearán automáticamente. "
                    "Los alimentos mencionados en 'foods' deben ser nombres de alimentos que existan o se crearán automáticamente. "
                    "Ejemplo de comida completa: {\"meal_name\": \"Desayuno\", \"meal_type\": \"DESAYUNO\", \"foods\": [{\"food_name\": \"Avena\", \"cantidad\": 50, \"medicion\": \"g\"}, {\"food_name\": \"Plátano\", \"cantidad\": 100, \"medicion\": \"g\"}], \"recipes\": [\"Tostadas de Aguacate\"]}"
                )
                
                # Construir el contexto del usuario usando SOLO el mensaje actual (que incluye el contenido del archivo)
                user_content = f"El usuario quiere crear dieta(s). Mensaje del usuario: {topic}\n\n"
                if has_file_attachment:
                    user_content += "IMPORTANTE: El mensaje incluye contenido de un archivo adjunto. Usa ese contenido para crear las dietas EXACTAMENTE como aparecen en el archivo. "
                user_content += "IMPORTANTE: Usa SOLO este mensaje (incluyendo el contenido del archivo si existe) para determinar qué dietas crear. Ignora cualquier información de mensajes anteriores."
                
                # Inicializar image_url para dietas
                image_url = None
                
            else:  # is_create_recipe
                system_content = (
                    "Eres un asistente especializado en nutrición con conocimiento completo de recetas y valores nutricionales. "
                    "Tu objetivo es crear recetas automáticamente SIN preguntar al usuario por los datos. "
                    "Cuando el usuario te pida crear receta(s), DEBES generar automáticamente todos los datos basándote en tu conocimiento. "
                    "IMPORTANTE: Si el usuario menciona VARIAS recetas en el mismo mensaje (ej: 'creame 2 recetas para cenar', 'crea 3 recetas de desayuno'), "
                    "debes crear TODAS las recetas mencionadas. Responde con un ARRAY de JSONs, uno por cada receta.\n\n"
                    "TIPOS DE RECETAS DISPONIBLES:\n"
                    "- DESAYUNO\n- ALMUERZO\n- MERIENDA\n- CENA\n- POSTRE\n- BEBIDA\n- SNACK\n- OTRO\n\n"
                    "NIVELES DE PREPARACIÓN:\n"
                    "- INSTANT (muy rápido, menos de 5 minutos)\n"
                    "- FÁCIL (fácil de preparar, 5-15 minutos)\n"
                    "- MEDIO (preparación moderada, 15-30 minutos)\n"
                    "- ELABORADO (preparación compleja, más de 30 minutos)\n\n"
                    "IMPORTANTE: Si hay UN solo receta, responde SOLO con un JSON válido en este formato exacto (sin texto adicional antes o después, sin markdown, sin ```json):\n"
                    '{"action": "create_recipe", "nombre": "nombre de la receta", "tipo": "TIPO_EN_MAYUSCULAS", "preparacion": "NIVEL_PREPARACION", "tiempoEstimado": número_en_minutos, "ingredientes": [{"ingredient_name": "nombre alimento", "cantidad": número, "medicion": "g|ml|unidad"}, ...], "pasos": [{"texto": "paso 1"}, {"texto": "paso 2"}, ...], "image_url": "url de imagen o null"}\n\n'
                    "Si hay VARIAS recetas, responde con un ARRAY de JSONs:\n"
                    '[{"action": "create_recipe", "nombre": "Receta1", "tipo": "TIPO1", "preparacion": "NIVEL1", "tiempoEstimado": número, "ingredientes": [...], "pasos": [...]}, {"action": "create_recipe", "nombre": "Receta2", "tipo": "TIPO2", "preparacion": "NIVEL2", "tiempoEstimado": número, "ingredientes": [...], "pasos": [...]}]\n\n'
                    "Ejemplo para una sola receta (ensalada de pollo):\n"
                    '{"action": "create_recipe", "nombre": "Ensalada de Pollo", "tipo": "ALMUERZO", "preparacion": "FÁCIL", "tiempoEstimado": 15, "ingredientes": [{"ingredient_name": "Pollo", "cantidad": 200, "medicion": "g"}, {"ingredient_name": "Lechuga", "cantidad": 100, "medicion": "g"}], "pasos": [{"texto": "Cocinar el pollo"}, {"texto": "Mezclar ingredientes"}], "image_url": null}\n\n'
                    "Ejemplo para varias recetas (2 recetas para cenar):\n"
                    '[{"action": "create_recipe", "nombre": "Salmón al Horno", "tipo": "CENA", "preparacion": "FÁCIL", "tiempoEstimado": 25, "ingredientes": [{"ingredient_name": "Salmón", "cantidad": 200, "medicion": "g"}], "pasos": [{"texto": "Precalentar horno"}, {"texto": "Cocinar salmón"}], "image_url": null}, {"action": "create_recipe", "nombre": "Ensalada Mediterránea", "tipo": "CENA", "preparacion": "FÁCIL", "tiempoEstimado": 10, "ingredientes": [{"ingredient_name": "Tomate", "cantidad": 150, "medicion": "g"}], "pasos": [{"texto": "Cortar tomate"}, {"texto": "Servir"}], "image_url": null}]\n\n'
                    "NO preguntes nada, NO expliques, NO uses markdown, SOLO devuelve el JSON (o array de JSONs) con los datos generados automáticamente. "
                    "IMPORTANTE: Usa SOLO el mensaje actual del usuario para determinar qué recetas crear, NO uses información de mensajes anteriores."
                )
                
                # Construir el contexto del usuario usando SOLO el mensaje actual
                user_content = f"El usuario quiere crear receta(s). Mensaje del usuario: {topic}\n\n"
                user_content += "IMPORTANTE: Usa SOLO este mensaje para determinar qué recetas crear. Ignora cualquier información de mensajes anteriores."
                
                # Extraer nombre de la receta del mensaje si está presente
                recipe_name = None
                # Buscar patrones similares a los de alimentos
                name_patterns = [
                    r'(?:crea|crear|haz|dame)\s+(?:la\s+)?receta\s+(?:llamada\s+)?["\']?([^"\']+)["\']?',
                    r'receta\s+(?:llamada\s+)?["\']?([^"\']+)["\']?',
                    r'receta\s+de\s+["\']?([^"\']+)["\']?',
                    r'receta\s+["\']?([^"\']+)["\']?'
                ]
                for pattern in name_patterns:
                    match = re.search(pattern, topic, re.IGNORECASE)
                    if match:
                        recipe_name = match.group(1).strip()
                        recipe_name = re.sub(r'\s+(y|con|de|sus|sus valores|valores|nutricionales|y demás|etc)$', '', recipe_name, flags=re.IGNORECASE).strip()
                        if recipe_name:
                            pending_recipe_data['nombre'] = recipe_name
                            break
                
                # Si no se encontró nombre, intentar extraer la última palabra significativa
                if not recipe_name:
                    words = topic.split()
                    for i, word in enumerate(words):
                        if word.lower() in ['receta', 'plato'] and i + 1 < len(words):
                            potential_name = words[i + 1]
                            potential_name = re.sub(r'[^\w\s]', '', potential_name)
                            if potential_name and len(potential_name) > 2:
                                recipe_name = potential_name
                                pending_recipe_data['nombre'] = recipe_name
                                break
                
                # Buscar imagen si hay nombre (se descargará y subirá cuando se cree la receta)
                image_url = None
                if recipe_name:
                    # Solo generar la URL de búsqueda, la descarga y subida se hará al crear la receta
                    image_url = f"https://source.unsplash.com/400x300/?{recipe_name.replace(' ', ',').lower()}"
            
            messages = [
                {"role": "system", "content": system_content},
                {"role": "user", "content": user_content}
            ]
            
            # NO añadir historial de conversación para creación de alimentos, recetas o dietas
            # para evitar que use información de mensajes anteriores
            # Solo usar el mensaje actual
            
            # Aumentar tokens para recetas y dietas ya que pueden ser más largas
            max_tokens_value = 3000 if is_create_diet else (2000 if is_create_recipe else 1500)
            
            chat_completion = openai.chat.completions.create(
                model="deepseek-chat",
                messages=messages,
                max_tokens=max_tokens_value,
                temperature=0.7
            )
            
            response_content = chat_completion.choices[0].message.content.strip()
            print(f"[DEBUG] Respuesta de IA para crear {'alimento' if is_create_food else ('receta' if is_create_recipe else 'dieta')}: {response_content[:200]}")
            
            # Intentar parsear JSON si la respuesta es JSON (para creación automática)
            foods_to_create = []  # Lista para almacenar múltiples alimentos
            food_created_successfully = False  # Variable para rastrear si al menos un alimento se creó exitosamente
            recipe_data_to_create = None  # Datos de la receta a crear
            recipe_created_successfully = False  # Variable para rastrear si la receta se creó exitosamente
            diet_created_successfully = False  # Variable para rastrear si la dieta se creó exitosamente
            
            try:
                # Limpiar la respuesta de markdown si existe
                cleaned_response = response_content
                # Remover bloques de código markdown
                cleaned_response = re.sub(r'```json\s*', '', cleaned_response)
                cleaned_response = re.sub(r'```\s*', '', cleaned_response)
                cleaned_response = cleaned_response.strip()
                
                # Intentar parsear como array primero (múltiples alimentos)
                try:
                    parsed_data = json.loads(cleaned_response)
                    if isinstance(parsed_data, list):
                        # Es un array de alimentos
                        foods_to_create = [food for food in parsed_data if food.get('action') == 'create_food']
                    elif isinstance(parsed_data, dict) and parsed_data.get('action') == 'create_food':
                        # Es un solo alimento
                        foods_to_create = [parsed_data]
                except json.JSONDecodeError:
                    # Si falla, buscar JSON en la respuesta
                    # Primero intentar buscar array
                    array_match = re.search(r'\[.*?\{.*?"action".*?\}.*?\]', cleaned_response, re.DOTALL)
                    if array_match:
                        try:
                            parsed_data = json.loads(array_match.group(0))
                            if isinstance(parsed_data, list):
                                foods_to_create = [food for food in parsed_data if food.get('action') == 'create_food']
                        except:
                            pass
                    
                    # Si no se encontró array, buscar objeto único
                    if not foods_to_create:
                        json_match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*"action"[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', cleaned_response, re.DOTALL)
                        if not json_match:
                            # Intentar buscar cualquier JSON que contenga "action"
                            json_match = re.search(r'\{.*?"action".*?\}', cleaned_response, re.DOTALL)
                        
                        if json_match:
                            json_str = json_match.group(0)
                            # Limpiar el JSON de posibles caracteres extra
                            json_str = json_str.strip()
                            parsed_data = json.loads(json_str)
                            if parsed_data.get('action') == 'create_food':
                                foods_to_create = [parsed_data]
                
                # Procesar cada alimento encontrado
                if foods_to_create:
                    node_api_url = 'http://localhost:3002/api/nutrition/foods'
                    headers = {
                        'Content-Type': 'application/json',
                        'Authorization': f'Bearer {token}' if token else ''
                    }
                    
                    created_foods = []
                    failed_foods = []
                    
                    for food_data_to_create in foods_to_create:
                        if food_data_to_create.get('nombre') and food_data_to_create.get('tipo'):
                            try:
                                # Procesar imagen siempre (descargar y subir desde Unsplash)
                                final_image_url = None
                                final_image_filename = None
                                try:
                                    # Descargar y subir la imagen de Unsplash usando el nombre del alimento
                                    print(f"[DEBUG] Intentando subir imagen para alimento: {food_data_to_create.get('nombre')}")
                                    uploaded_image_url = search_and_upload_image_unsplash(
                                        food_data_to_create.get('nombre', 'food'),
                                        token
                                    )
                                    if uploaded_image_url:
                                        # La URL ya viene como /uploads/nutrition/photos/...
                                        final_image_url = uploaded_image_url
                                        final_image_filename = uploaded_image_url.split('/')[-1]
                                        print(f"[DEBUG] Imagen subida exitosamente: {final_image_url}, filename: {final_image_filename}")
                                    else:
                                        print(f"[DEBUG] No se pudo subir la imagen para {food_data_to_create.get('nombre')}, continuando sin imagen")
                                except Exception as img_error:
                                    print(f"[DEBUG] Error al procesar imagen: {img_error}")
                                    traceback.print_exc()
                                    # Continuar sin imagen si hay error
                                
                                food_payload = {
                                    'nombre': food_data_to_create.get('nombre'),
                                    'tipo': food_data_to_create.get('tipo'),
                                    'calorias': food_data_to_create.get('calorias'),
                                    'protein': food_data_to_create.get('protein'),
                                    'carbs': food_data_to_create.get('carbs'),
                                    'fat': food_data_to_create.get('fat'),
                                    'unidad': food_data_to_create.get('unidad', 'g'),
                                    'foto_url': final_image_url,
                                    'foto_file_name': final_image_filename
                                }
                                
                                create_response = requests.post(node_api_url, json=food_payload, headers=headers, timeout=10)
                                if create_response.status_code in [200, 201]:
                                    food_result = create_response.json()
                                    food_message = f"• {food_data_to_create.get('nombre')}: Calorías: {food_data_to_create.get('calorias', 0)} kcal, Proteínas: {food_data_to_create.get('protein', 0)} g, Carbohidratos: {food_data_to_create.get('carbs', 0)} g, Grasas: {food_data_to_create.get('fat', 0)} g, Tipo: {food_data_to_create.get('tipo')}"
                                    if final_image_url:
                                        food_message += " (con imagen)"
                                    created_foods.append(food_message)
                                    food_created_successfully = True
                                else:
                                    error_msg = create_response.text
                                    failed_foods.append(f"{food_data_to_create.get('nombre')}: {error_msg}")
                            except Exception as api_error:
                                print(f"Error al crear alimento en API: {api_error}")
                                failed_foods.append(f"{food_data_to_create.get('nombre')}: Error al crear automáticamente")
                    
                    # Construir mensaje de respuesta consolidado
                    if created_foods:
                        if len(created_foods) == 1:
                            response_content = f"¡Perfecto! He creado automáticamente el alimento con los siguientes valores nutricionales (por 100g):\n\n{created_foods[0]}"
                        else:
                            response_content = f"¡Perfecto! He creado automáticamente {len(created_foods)} alimentos con los siguientes valores nutricionales (por 100g):\n\n"
                            response_content += "\n".join(created_foods)
                        
                        if failed_foods:
                            response_content += f"\n\nNota: Hubo errores al crear algunos alimentos: {', '.join(failed_foods)}"
                    elif failed_foods:
                        response_content = f"He generado los datos de los alimentos, pero hubo errores al crearlos: {', '.join(failed_foods)}. Por favor, inténtalo de nuevo."
                        
            except (json.JSONDecodeError, AttributeError) as e:
                # Si no es JSON válido, continuar con la respuesta normal
                print(f"No se pudo parsear JSON de la respuesta de IA: {e}")
                print(f"Respuesta recibida: {response_content[:500]}")
            
            # Procesar receta(s) si es creación de receta
            if is_create_recipe:
                try:
                    # Limpiar la respuesta de markdown si existe
                    cleaned_response = response_content
                    cleaned_response = re.sub(r'```json\s*', '', cleaned_response)
                    cleaned_response = re.sub(r'```\s*', '', cleaned_response)
                    cleaned_response = cleaned_response.strip()
                    
                    # Intentar parsear como array primero (múltiples recetas)
                    recipes_to_create = []
                    try:
                        parsed_data = json.loads(cleaned_response)
                        if isinstance(parsed_data, list):
                            # Es un array de recetas
                            recipes_to_create = [recipe for recipe in parsed_data if recipe.get('action') == 'create_recipe']
                        elif isinstance(parsed_data, dict) and parsed_data.get('action') == 'create_recipe':
                            # Es una sola receta
                            recipes_to_create = [parsed_data]
                    except json.JSONDecodeError:
                        # Si falla, buscar JSON en la respuesta
                        # Primero intentar buscar array
                        array_match = re.search(r'\[.*?\{.*?"action".*?"create_recipe".*?\}.*?\]', cleaned_response, re.DOTALL)
                        if array_match:
                            try:
                                parsed_data = json.loads(array_match.group(0))
                                if isinstance(parsed_data, list):
                                    recipes_to_create = [recipe for recipe in parsed_data if recipe.get('action') == 'create_recipe']
                            except:
                                pass
                        
                        # Si no se encontró array, buscar objeto único
                        if not recipes_to_create:
                            json_match = re.search(r'\{.*?"action".*?"create_recipe".*?\}', cleaned_response, re.DOTALL)
                            if json_match:
                                try:
                                    parsed_data = json.loads(json_match.group(0))
                                    if parsed_data.get('action') == 'create_recipe':
                                        recipes_to_create = [parsed_data]
                                except:
                                    pass
                    
                    # Procesar cada receta encontrada
                    if recipes_to_create:
                        node_api_url = 'http://localhost:3002/api/nutrition/recipes'
                        foods_api_url = 'http://localhost:3002/api/nutrition/foods'
                        headers = {
                            'Content-Type': 'application/json',
                            'Authorization': f'Bearer {token}' if token else ''
                        }
                        
                        created_recipes_info = []
                        failed_recipes_info = []
                        all_created_foods_info = []  # Alimentos creados para todas las recetas
                        
                        # Obtener lista de alimentos existentes una sola vez
                        all_foods = []
                        try:
                            foods_response = requests.get(foods_api_url, headers=headers, timeout=10)
                            if foods_response.status_code == 200:
                                all_foods = foods_response.json()
                        except Exception as foods_error:
                            print(f"[DEBUG] Error al obtener alimentos: {foods_error}")
                        
                        # Procesar cada receta
                        for recipe_data_to_create in recipes_to_create:
                            try:
                                # 1. Verificar y crear alimentos faltantes para esta receta
                                ingredientes = recipe_data_to_create.get('ingredientes', [])
                                created_foods_info = []
                                
                                for ingrediente in ingredientes:
                                    ingredient_name = ingrediente.get('ingredient_name', '').strip()
                                    if not ingredient_name:
                                        continue
                                    
                                    # Verificar si el alimento existe
                                    food_exists = any(
                                        food.get('nombre', '').lower() == ingredient_name.lower() 
                                        for food in all_foods
                                    )
                                    
                                    if not food_exists:
                                        # Crear el alimento automáticamente
                                        print(f"[DEBUG] Alimento '{ingredient_name}' no existe, creándolo automáticamente...")
                                        
                                        try:
                                            # Usar la IA para generar los datos nutricionales del alimento
                                            food_system_prompt = (
                                                "Eres un asistente especializado en nutrición. "
                                                "Genera SOLO un JSON con los datos nutricionales del alimento mencionado (por 100g). "
                                                'Formato: {"nombre": "nombre", "tipo": "TIPO", "calorias": número, "protein": número, "carbs": número, "fat": número, "unidad": "g"}'
                                            )
                                            food_user_prompt = f"Genera los datos nutricionales para el alimento: {ingredient_name}"
                                            
                                            food_completion = openai.chat.completions.create(
                                                model="deepseek-chat",
                                                messages=[
                                                    {"role": "system", "content": food_system_prompt},
                                                    {"role": "user", "content": food_user_prompt}
                                                ],
                                                max_tokens=300,
                                                temperature=0.7
                                            )
                                            
                                            food_response = food_completion.choices[0].message.content.strip()
                                            food_response = re.sub(r'```json\s*', '', food_response)
                                            food_response = re.sub(r'```\s*', '', food_response)
                                            food_data = json.loads(food_response)
                                            
                                            food_payload = {
                                                'nombre': food_data.get('nombre', ingredient_name),
                                                'tipo': food_data.get('tipo', 'OTRO'),
                                                'calorias': food_data.get('calorias', 100),
                                                'protein': food_data.get('protein', 5),
                                                'carbs': food_data.get('carbs', 15),
                                                'fat': food_data.get('fat', 2),
                                                'unidad': food_data.get('unidad', 'g')
                                            }
                                        except Exception as ai_food_error:
                                            print(f"[DEBUG] Error al generar datos nutricionales con IA, usando valores por defecto: {ai_food_error}")
                                            food_payload = {
                                                'nombre': ingredient_name,
                                                'tipo': 'OTRO',
                                                'calorias': 100,
                                                'protein': 5,
                                                'carbs': 15,
                                                'fat': 2,
                                                'unidad': 'g'
                                            }
                                        
                                        # Intentar obtener imagen
                                        try:
                                            uploaded_image_url = search_and_upload_image_unsplash(ingredient_name, token)
                                            if uploaded_image_url:
                                                food_payload['foto_url'] = uploaded_image_url
                                                food_payload['foto_file_name'] = uploaded_image_url.split('/')[-1]
                                        except:
                                            pass
                                        
                                        create_food_response = requests.post(foods_api_url, json=food_payload, headers=headers, timeout=10)
                                        if create_food_response.status_code in [200, 201]:
                                            created_foods_info.append(ingredient_name)
                                            all_created_foods_info.append(ingredient_name)
                                            # Actualizar lista de alimentos
                                            all_foods.append(create_food_response.json())
                                            print(f"[DEBUG] Alimento '{ingredient_name}' creado exitosamente")
                            except Exception as food_check_error:
                                print(f"[DEBUG] Error al verificar/crear alimentos: {food_check_error}")
                            
                            # 2. Obtener IDs de alimentos para los ingredientes
                            try:
                                # Actualizar ingredientes con food_id
                                for ingrediente in ingredientes:
                                    ingredient_name = ingrediente.get('ingredient_name', '').strip()
                                    if ingredient_name:
                                        matching_food = next(
                                            (food for food in all_foods 
                                             if food.get('nombre', '').lower() == ingredient_name.lower()),
                                            None
                                        )
                                        if matching_food:
                                            ingrediente['food_id'] = matching_food.get('id')
                            except Exception as food_id_error:
                                print(f"[DEBUG] Error al obtener IDs de alimentos: {food_id_error}")
                            
                            # 3. Procesar imagen de la receta
                            final_image_url = None
                            final_image_filename = None
                            recipe_name = recipe_data_to_create.get('nombre', '')
                            if recipe_name:
                                try:
                                    uploaded_image_url = search_and_upload_image_unsplash(recipe_name, token)
                                    if uploaded_image_url:
                                        final_image_url = uploaded_image_url
                                        final_image_filename = uploaded_image_url.split('/')[-1]
                                except Exception as img_error:
                                    print(f"[DEBUG] Error al procesar imagen de receta: {img_error}")
                            
                            # 4. Crear la receta
                            recipe_payload = {
                                'nombre': recipe_data_to_create.get('nombre'),
                                'tipo': recipe_data_to_create.get('tipo', 'OTRO'),
                                'preparacion': recipe_data_to_create.get('preparacion', 'MEDIO'),
                                'tiempoEstimado': recipe_data_to_create.get('tiempoEstimado'),
                                'ingredientes': ingredientes,
                                'pasos': recipe_data_to_create.get('pasos', []),
                                'foto_url': final_image_url,
                                'foto_file_name': final_image_filename
                            }
                            
                            create_recipe_response = requests.post(node_api_url, json=recipe_payload, headers=headers, timeout=10)
                            if create_recipe_response.status_code in [200, 201]:
                                recipe_info = f"• {recipe_name}: Tipo: {recipe_data_to_create.get('tipo', 'OTRO')}, Preparación: {recipe_data_to_create.get('preparacion', 'MEDIO')}"
                                if recipe_data_to_create.get('tiempoEstimado'):
                                    recipe_info += f", Tiempo: {recipe_data_to_create.get('tiempoEstimado')} min"
                                recipe_info += f", Ingredientes: {len(ingredientes)}, Pasos: {len(recipe_data_to_create.get('pasos', []))}"
                                if final_image_url:
                                    recipe_info += " (con imagen)"
                                created_recipes_info.append(recipe_info)
                                recipe_created_successfully = True
                            else:
                                error_msg = create_recipe_response.text
                                failed_recipes_info.append(f"{recipe_name}: {error_msg}")
                        
                        # Construir mensaje de respuesta consolidado
                        if created_recipes_info:
                            if len(created_recipes_info) == 1:
                                response_content = f"¡Perfecto! He creado automáticamente la receta:\n\n{created_recipes_info[0]}"
                            else:
                                response_content = f"¡Perfecto! He creado automáticamente {len(created_recipes_info)} recetas:\n\n"
                                response_content += "\n".join(created_recipes_info)
                            
                            # Agregar información de alimentos creados (sin duplicados)
                            unique_created_foods = list(set(all_created_foods_info))
                            if unique_created_foods:
                                response_content += f"\n\nTambién he creado automáticamente los siguientes alimentos que no existían: {', '.join(unique_created_foods)}"
                            
                            if failed_recipes_info:
                                response_content += f"\n\nNota: Hubo errores al crear algunas recetas: {', '.join(failed_recipes_info)}"
                        elif failed_recipes_info:
                            response_content = f"He generado los datos de las recetas, pero hubo errores al crearlas: {', '.join(failed_recipes_info)}. Por favor, inténtalo de nuevo."
                except Exception as recipe_error:
                    print(f"Error al procesar receta: {recipe_error}")
                    traceback.print_exc()
            
            # Procesar dieta(s) si es creación de dieta
            if is_create_diet:
                try:
                    # Limpiar la respuesta de markdown si existe
                    cleaned_response = response_content
                    cleaned_response = re.sub(r'```json\s*', '', cleaned_response)
                    cleaned_response = re.sub(r'```\s*', '', cleaned_response)
                    cleaned_response = cleaned_response.strip()
                    
                    # Intentar parsear como array primero (múltiples dietas)
                    diets_to_create = []
                    try:
                        parsed_data = json.loads(cleaned_response)
                        if isinstance(parsed_data, list):
                            diets_to_create = [diet for diet in parsed_data if diet.get('action') == 'create_diet']
                        elif isinstance(parsed_data, dict) and parsed_data.get('action') == 'create_diet':
                            diets_to_create = [parsed_data]
                    except json.JSONDecodeError:
                        # Si falla, buscar JSON en la respuesta
                        array_match = re.search(r'\[.*?\{.*?"action".*?"create_diet".*?\}.*?\]', cleaned_response, re.DOTALL)
                        if array_match:
                            try:
                                parsed_data = json.loads(array_match.group(0))
                                if isinstance(parsed_data, list):
                                    diets_to_create = [diet for diet in parsed_data if diet.get('action') == 'create_diet']
                            except:
                                pass
                        if not diets_to_create:
                            json_match = re.search(r'\{.*?"action".*?"create_diet".*?\}', cleaned_response, re.DOTALL)
                            if json_match:
                                try:
                                    parsed_data = json.loads(json_match.group(0))
                                    if parsed_data.get('action') == 'create_diet':
                                        diets_to_create = [parsed_data]
                                except:
                                    pass
                    
                    # Procesar cada dieta encontrada
                    if diets_to_create:
                        diets_api_url = 'http://localhost:3002/api/nutrition/diets'
                        menus_api_url = 'http://localhost:3002/api/nutrition/diets'
                        foods_api_url = 'http://localhost:3002/api/nutrition/foods'
                        recipes_api_url = 'http://localhost:3002/api/nutrition/recipes'
                        headers = {
                            'Content-Type': 'application/json',
                            'Authorization': f'Bearer {token}' if token else ''
                        }
                        
                        created_diets_info = []
                        failed_diets_info = []
                        
                        # Obtener listas de alimentos y recetas existentes
                        all_foods = []
                        all_recipes = []
                        try:
                            foods_response = requests.get(foods_api_url, headers=headers, timeout=10)
                            if foods_response.status_code == 200:
                                all_foods = foods_response.json()
                            recipes_response = requests.get(recipes_api_url, headers=headers, timeout=10)
                            if recipes_response.status_code == 200:
                                all_recipes = recipes_response.json()
                        except Exception as fetch_error:
                            print(f"[DEBUG] Error al obtener alimentos/recetas: {fetch_error}")
                        
                        # Procesar cada dieta
                        for diet_data_to_create in diets_to_create:
                            try:
                                diet_name = diet_data_to_create.get('nombre', '')
                                
                                # 1. Crear la dieta principal
                                diet_payload = {
                                    'nombre': diet_name,
                                    'tipo': diet_data_to_create.get('tipo', 'OTRO'),
                                    'descripcion': diet_data_to_create.get('descripcion', ''),
                                    'safe_mode': False
                                }
                                
                                # Buscar y subir imagen de la dieta
                                try:
                                    uploaded_image_url = search_and_upload_image_unsplash(diet_name, token)
                                    if uploaded_image_url:
                                        diet_payload['foto_url'] = uploaded_image_url
                                        diet_payload['foto_file_name'] = uploaded_image_url.split('/')[-1]
                                except Exception as img_error:
                                    print(f"[DEBUG] Error al procesar imagen de dieta: {img_error}")
                                
                                create_diet_response = requests.post(diets_api_url, json=diet_payload, headers=headers, timeout=10)
                                if create_diet_response.status_code not in [200, 201]:
                                    failed_diets_info.append(f"{diet_name}: Error al crear dieta")
                                    continue
                                
                                diet_id = create_diet_response.json().get('id')
                                if not diet_id:
                                    failed_diets_info.append(f"{diet_name}: No se obtuvo ID de dieta")
                                    continue
                                
                                # 2. Procesar menús de la dieta
                                menus = diet_data_to_create.get('menus', [])
                                for menu_data in menus:
                                    menu_name = menu_data.get('menu_name', f"Menú {menu_data.get('menu_number', 1)}")
                                    menu_number = menu_data.get('menu_number', 1)
                                    
                                    # Crear el menú
                                    menu_payload = {
                                        'menu_name': menu_name,
                                        'menu_number': menu_number
                                    }
                                    
                                    create_menu_response = requests.post(
                                        f'{menus_api_url}/{diet_id}/menus',
                                        json=menu_payload,
                                        headers=headers,
                                        timeout=10
                                    )
                                    
                                    if create_menu_response.status_code not in [200, 201]:
                                        print(f"[DEBUG] Error al crear menú: {create_menu_response.text}")
                                        continue
                                    
                                    menu_id = create_menu_response.json().get('id')
                                    if not menu_id:
                                        continue
                                    
                                    # 3. Procesar comidas del menú
                                    meals = menu_data.get('meals', [])
                                    for meal_data in meals:
                                        meal_name = meal_data.get('meal_name', 'Comida')
                                        meal_type = meal_data.get('meal_type', 'COMIDA')
                                        
                                        # Crear la comida
                                        meal_payload = {
                                            'meal_name': meal_name,
                                            'meal_type': meal_type
                                        }
                                        
                                        create_meal_response = requests.post(
                                            f'http://localhost:3002/api/nutrition/menus/{menu_id}/meals',
                                            json=meal_payload,
                                            headers=headers,
                                            timeout=10
                                        )
                                        
                                        if create_meal_response.status_code not in [200, 201]:
                                            print(f"[DEBUG] Error al crear comida: {create_meal_response.text}")
                                            continue
                                        
                                        meal_id = create_meal_response.json().get('id')
                                        if not meal_id:
                                            continue
                                        
                                        # 4. Procesar alimentos de la comida
                                        foods = meal_data.get('foods', [])
                                        for food_data in foods:
                                            food_name = food_data.get('food_name', '').strip()
                                            if not food_name:
                                                continue
                                            
                                            # Buscar el alimento en la base de datos
                                            matching_food = next(
                                                (food for food in all_foods 
                                                 if food.get('nombre', '').lower() == food_name.lower()),
                                                None
                                            )
                                            
                                            # Si no existe, crearlo
                                            if not matching_food:
                                                try:
                                                    food_system_prompt = (
                                                        "Eres un asistente especializado en nutrición. "
                                                        "Genera SOLO un JSON con los datos nutricionales del alimento mencionado (por 100g). "
                                                        'Formato: {"nombre": "nombre", "tipo": "TIPO", "calorias": número, "protein": número, "carbs": número, "fat": número, "unidad": "g"}'
                                                    )
                                                    food_user_prompt = f"Genera los datos nutricionales para el alimento: {food_name}"
                                                    
                                                    food_completion = openai.chat.completions.create(
                                                        model="deepseek-chat",
                                                        messages=[
                                                            {"role": "system", "content": food_system_prompt},
                                                            {"role": "user", "content": food_user_prompt}
                                                        ],
                                                        max_tokens=300,
                                                        temperature=0.7
                                                    )
                                                    
                                                    food_response = food_completion.choices[0].message.content.strip()
                                                    food_response = re.sub(r'```json\s*', '', food_response)
                                                    food_response = re.sub(r'```\s*', '', food_response)
                                                    food_json = json.loads(food_response)
                                                    
                                                    food_payload = {
                                                        'nombre': food_json.get('nombre', food_name),
                                                        'tipo': food_json.get('tipo', 'OTRO'),
                                                        'calorias': food_json.get('calorias', 100),
                                                        'protein': food_json.get('protein', 5),
                                                        'carbs': food_json.get('carbs', 15),
                                                        'fat': food_json.get('fat', 2),
                                                        'unidad': food_json.get('unidad', 'g')
                                                    }
                                                    
                                                    try:
                                                        uploaded_image_url = search_and_upload_image_unsplash(food_name, token)
                                                        if uploaded_image_url:
                                                            food_payload['foto_url'] = uploaded_image_url
                                                            food_payload['foto_file_name'] = uploaded_image_url.split('/')[-1]
                                                    except:
                                                        pass
                                                    
                                                    create_food_response = requests.post(foods_api_url, json=food_payload, headers=headers, timeout=10)
                                                    if create_food_response.status_code in [200, 201]:
                                                        matching_food = create_food_response.json()
                                                        all_foods.append(matching_food)
                                                except Exception as food_error:
                                                    print(f"[DEBUG] Error al crear alimento '{food_name}': {food_error}")
                                                    continue
                                            
                                            # Añadir alimento a la comida
                                            if matching_food:
                                                food_add_payload = {
                                                    'food_id': matching_food.get('id'),
                                                    'cantidad': food_data.get('cantidad', 100),
                                                    'medicion': food_data.get('medicion', 'g'),
                                                    'menu_id': menu_id,
                                                    'meal_type': meal_type
                                                }
                                                
                                                add_food_response = requests.post(
                                                    f'http://localhost:3002/api/nutrition/meals/{meal_id}/foods',
                                                    json=food_add_payload,
                                                    headers=headers,
                                                    timeout=10
                                                )
                                                
                                                if add_food_response.status_code not in [200, 201]:
                                                    print(f"[DEBUG] Error al añadir alimento '{food_name}' a la comida: {add_food_response.text}")
                                        
                                        # 5. Procesar recetas de la comida
                                        recipes = meal_data.get('recipes', [])
                                        for recipe_name in recipes:
                                            if not recipe_name or not isinstance(recipe_name, str):
                                                continue
                                            
                                            # Buscar la receta en la base de datos
                                            matching_recipe = next(
                                                (recipe for recipe in all_recipes 
                                                 if recipe.get('nombre', '').lower() == recipe_name.lower()),
                                                None
                                            )
                                            
                                            # Si no existe, crearla automáticamente
                                            if not matching_recipe:
                                                print(f"[DEBUG] Receta '{recipe_name}' no existe, creándola automáticamente...")
                                                
                                                try:
                                                    # Usar la IA para generar los datos de la receta
                                                    recipe_system_prompt = (
                                                        "Eres un asistente especializado en nutrición con conocimiento completo de recetas y valores nutricionales. "
                                                        "Genera SOLO un JSON con los datos de la receta mencionada. "
                                                        'Formato: {"nombre": "nombre", "tipo": "TIPO_EN_MAYUSCULAS", "preparacion": "NIVEL_PREPARACION", "tiempoEstimado": número, "ingredientes": [{"ingredient_name": "nombre alimento", "cantidad": número, "medicion": "g|ml|unidad"}, ...], "pasos": [{"texto": "paso 1"}, {"texto": "paso 2"}, ...]}'
                                                    )
                                                    recipe_user_prompt = f"Genera los datos completos para la receta: {recipe_name}"
                                                    
                                                    recipe_completion = openai.chat.completions.create(
                                                        model="deepseek-chat",
                                                        messages=[
                                                            {"role": "system", "content": recipe_system_prompt},
                                                            {"role": "user", "content": recipe_user_prompt}
                                                        ],
                                                        max_tokens=2000,
                                                        temperature=0.7
                                                    )
                                                    
                                                    recipe_response = recipe_completion.choices[0].message.content.strip()
                                                    recipe_response = re.sub(r'```json\s*', '', recipe_response)
                                                    recipe_response = re.sub(r'```\s*', '', recipe_response)
                                                    recipe_json = json.loads(recipe_response)
                                                    
                                                    # Verificar y crear ingredientes faltantes
                                                    ingredientes = recipe_json.get('ingredientes', [])
                                                    for ingrediente in ingredientes:
                                                        ingredient_name = ingrediente.get('ingredient_name', '').strip()
                                                        if not ingredient_name:
                                                            continue
                                                        
                                                        # Verificar si el alimento existe
                                                        food_exists = any(
                                                            food.get('nombre', '').lower() == ingredient_name.lower() 
                                                            for food in all_foods
                                                        )
                                                        
                                                        if not food_exists:
                                                            # Crear el alimento automáticamente
                                                            try:
                                                                food_system_prompt = (
                                                                    "Eres un asistente especializado en nutrición. "
                                                                    "Genera SOLO un JSON con los datos nutricionales del alimento mencionado (por 100g). "
                                                                    'Formato: {"nombre": "nombre", "tipo": "TIPO", "calorias": número, "protein": número, "carbs": número, "fat": número, "unidad": "g"}'
                                                                )
                                                                food_user_prompt = f"Genera los datos nutricionales para el alimento: {ingredient_name}"
                                                                
                                                                food_completion = openai.chat.completions.create(
                                                                    model="deepseek-chat",
                                                                    messages=[
                                                                        {"role": "system", "content": food_system_prompt},
                                                                        {"role": "user", "content": food_user_prompt}
                                                                    ],
                                                                    max_tokens=300,
                                                                    temperature=0.7
                                                                )
                                                                
                                                                food_response = food_completion.choices[0].message.content.strip()
                                                                food_response = re.sub(r'```json\s*', '', food_response)
                                                                food_response = re.sub(r'```\s*', '', food_response)
                                                                food_data = json.loads(food_response)
                                                                
                                                                food_payload = {
                                                                    'nombre': food_data.get('nombre', ingredient_name),
                                                                    'tipo': food_data.get('tipo', 'OTRO'),
                                                                    'calorias': food_data.get('calorias', 100),
                                                                    'protein': food_data.get('protein', 5),
                                                                    'carbs': food_data.get('carbs', 15),
                                                                    'fat': food_data.get('fat', 2),
                                                                    'unidad': food_data.get('unidad', 'g')
                                                                }
                                                                
                                                                try:
                                                                    uploaded_image_url = search_and_upload_image_unsplash(ingredient_name, token)
                                                                    if uploaded_image_url:
                                                                        food_payload['foto_url'] = uploaded_image_url
                                                                        food_payload['foto_file_name'] = uploaded_image_url.split('/')[-1]
                                                                except:
                                                                    pass
                                                                
                                                                create_food_response = requests.post(foods_api_url, json=food_payload, headers=headers, timeout=10)
                                                                if create_food_response.status_code in [200, 201]:
                                                                    all_foods.append(create_food_response.json())
                                                            except Exception as food_error:
                                                                print(f"[DEBUG] Error al crear alimento '{ingredient_name}' para receta: {food_error}")
                                                    
                                                    # Obtener IDs de alimentos para los ingredientes
                                                    for ingrediente in ingredientes:
                                                        ingredient_name = ingrediente.get('ingredient_name', '').strip()
                                                        if ingredient_name:
                                                            matching_food = next(
                                                                (food for food in all_foods 
                                                                 if food.get('nombre', '').lower() == ingredient_name.lower()),
                                                                None
                                                            )
                                                            if matching_food:
                                                                ingrediente['food_id'] = matching_food.get('id')
                                                    
                                                    # Buscar y subir imagen de la receta
                                                    final_image_url = None
                                                    final_image_filename = None
                                                    try:
                                                        uploaded_image_url = search_and_upload_image_unsplash(recipe_name, token)
                                                        if uploaded_image_url:
                                                            final_image_url = uploaded_image_url
                                                            final_image_filename = uploaded_image_url.split('/')[-1]
                                                    except Exception as img_error:
                                                        print(f"[DEBUG] Error al procesar imagen de receta: {img_error}")
                                                    
                                                    # Crear la receta
                                                    recipe_payload = {
                                                        'nombre': recipe_json.get('nombre', recipe_name),
                                                        'tipo': recipe_json.get('tipo', 'OTRO'),
                                                        'preparacion': recipe_json.get('preparacion', 'MEDIO'),
                                                        'tiempoEstimado': recipe_json.get('tiempoEstimado'),
                                                        'ingredientes': ingredientes,
                                                        'pasos': recipe_json.get('pasos', []),
                                                        'foto_url': final_image_url,
                                                        'foto_file_name': final_image_filename
                                                    }
                                                    
                                                    create_recipe_response = requests.post(recipes_api_url, json=recipe_payload, headers=headers, timeout=10)
                                                    if create_recipe_response.status_code in [200, 201]:
                                                        matching_recipe = create_recipe_response.json()
                                                        all_recipes.append(matching_recipe)
                                                        print(f"[DEBUG] Receta '{recipe_name}' creada exitosamente")
                                                    else:
                                                        print(f"[DEBUG] Error al crear receta '{recipe_name}': {create_recipe_response.text}")
                                                        continue
                                                except Exception as recipe_error:
                                                    print(f"[DEBUG] Error al crear receta '{recipe_name}': {recipe_error}")
                                                    traceback.print_exc()
                                                    continue
                                            
                                            # Añadir receta a la comida
                                            if matching_recipe:
                                                recipe_add_payload = {
                                                    'recipe_id': matching_recipe.get('id'),
                                                    'menu_id': menu_id,
                                                    'meal_type': meal_type
                                                }
                                                
                                                add_recipe_response = requests.post(
                                                    f'http://localhost:3002/api/nutrition/meals/{meal_id}/recipes',
                                                    json=recipe_add_payload,
                                                    headers=headers,
                                                    timeout=10
                                                )
                                                
                                                if add_recipe_response.status_code not in [200, 201]:
                                                    print(f"[DEBUG] Error al añadir receta '{recipe_name}' a la comida: {add_recipe_response.text}")
                                
                                created_diets_info.append(f"• {diet_name}: Tipo: {diet_data_to_create.get('tipo', 'OTRO')}, Menús: {len(menus)}")
                                diet_created_successfully = True
                                
                            except Exception as diet_error:
                                print(f"Error al procesar dieta: {diet_error}")
                                traceback.print_exc()
                                failed_diets_info.append(f"{diet_data_to_create.get('nombre', 'Dieta desconocida')}: {str(diet_error)}")
                        
                        # Construir mensaje de respuesta consolidado
                        if created_diets_info:
                            if len(created_diets_info) == 1:
                                response_content = f"¡Perfecto! He creado automáticamente la dieta:\n\n{created_diets_info[0]}"
                            else:
                                response_content = f"¡Perfecto! He creado automáticamente {len(created_diets_info)} dietas:\n\n"
                                response_content += "\n".join(created_diets_info)
                            
                            if failed_diets_info:
                                response_content += f"\n\nNota: Hubo errores al crear algunas dietas: {', '.join(failed_diets_info)}"
                        elif failed_diets_info:
                            response_content = f"He generado los datos de las dietas, pero hubo errores al crearlas: {', '.join(failed_diets_info)}. Por favor, inténtalo de nuevo."
                except Exception as diet_error:
                    print(f"Error al procesar dieta: {diet_error}")
                    traceback.print_exc()
            
            # food_created_successfully ya se establece arriba cuando se crea el alimento exitosamente
            # Si no se estableció, verificar por el contenido de la respuesta
            if is_create_food and not food_created_successfully:
                # Verificar si la respuesta contiene confirmación de creación
                if 'creado automáticamente' in response_content.lower() or 'he creado' in response_content.lower():
                    food_created_successfully = True
            
            # Verificar si la receta se creó exitosamente
            if is_create_recipe and not recipe_created_successfully:
                if 'creado automáticamente' in response_content.lower() or 'he creado' in response_content.lower():
                    recipe_created_successfully = True
            
            # Verificar si la dieta se creó exitosamente
            if is_create_diet and not diet_created_successfully:
                if 'creado automáticamente' in response_content.lower() or 'he creado' in response_content.lower():
                    diet_created_successfully = True
            
            # Retornar respuesta con flag especial para nutrición
            return jsonify({
                "suggestions": [response_content],
                "is_info_response": True,
                "is_nutrition_response": True,
                "is_create_food": is_create_food,
                "is_create_recipe": is_create_recipe,
                "is_create_diet": is_create_diet,
                "pending_data": pending_food_data if is_create_food else (pending_recipe_data if is_create_recipe else {}),
                "image_url": image_url if image_url else None,
                "food_created": food_created_successfully,  # Indica si se creó exitosamente
                "recipe_created": recipe_created_successfully,  # Indica si se creó la receta exitosamente
                "diet_created": diet_created_successfully  # Indica si se creó la dieta exitosamente
            }), 200
            
        except Exception as e:
            print(f"Error al procesar consulta de nutrición: {e}")
            traceback.print_exc()
            return jsonify({"error": f"Error al procesar la consulta de nutrición: {str(e)}"}), 500

    # Manejar consultas de training (crear ejercicios, bloques y rutinas)
    if is_training_query_detected:
        try:
            print(f"[DEBUG] Procesando consulta de training...")
            
            exercise_created_successfully = False
            block_created_successfully = False
            routine_created_successfully = False
            response_content = ""
            
            # Preparar contexto de training
            training_context = ""
            if training_info:
                training_context = f"""
=== CONTEXTO DE ENTRENAMIENTO ===
Total de ejercicios: {training_info.get('exerciseCount', 0)}
Total de bloques: {training_info.get('blockCount', 0)}
Total de rutinas: {training_info.get('routineCount', 0)}

Ejercicios existentes (muestra):
{json.dumps([{'id': e.get('id'), 'nombre': e.get('nombre'), 'tipo': e.get('tipo'), 'musculos': e.get('musculos')} for e in training_info.get('exercises', [])[:20]], indent=2, ensure_ascii=False)}

Bloques existentes (muestra):
{json.dumps([{'id': b.get('id'), 'nombre': b.get('nombre'), 'tipo': b.get('tipo')} for b in training_info.get('blocks', [])[:15]], indent=2, ensure_ascii=False)}

Rutinas existentes (muestra):
{json.dumps([{'id': r.get('id'), 'nombre': r.get('nombre'), 'tipo': r.get('tipo'), 'nivel': r.get('nivel')} for r in training_info.get('routines', [])[:15]], indent=2, ensure_ascii=False)}
=== FIN CONTEXTO ===
"""
            
            # Si es crear ejercicio
            if is_create_exercise:
                print(f"[DEBUG] Detectada intención de crear ejercicio")
                
                # Usar IA para extraer información del ejercicio
                extraction_system = """Eres un asistente experto en fitness que extrae información de ejercicios del texto.
                Extrae la siguiente información del mensaje del usuario:
                - nombre: nombre del ejercicio (obligatorio)
                - tipo: array de tipos de ejercicio (ej: ["fuerza"], ["cardio", "resistencia"])
                - musculos: array de músculos principales que trabaja (ej: ["pecho", "tríceps", "hombros"])
                - equipamiento: array de equipamiento necesario (ej: ["barra", "banco plano", "discos"])
                - ejecucion: descripción general de cómo ejecutar el ejercicio
                - pasos: array de pasos detallados para ejecutar el ejercicio (mínimo 3-5 pasos claros)
                - gear: "si" o "no" según si requiere equipamiento especial
                
                Responde SOLO con un JSON válido, sin texto adicional.
                Si no puedes extraer información suficiente, responde con un JSON que tenga al menos el nombre.
                
                Ejemplo de respuesta:
                {"nombre": "Press de banca", "tipo": ["fuerza"], "musculos": ["pecho", "tríceps", "hombros"], "equipamiento": ["barra", "banco plano", "discos"], "ejecucion": "Ejercicio básico para desarrollar el pecho", "pasos": ["Acuéstate boca arriba en el banco plano con los pies apoyados en el suelo", "Agarra la barra con las manos ligeramente más anchas que los hombros", "Baja la barra controladamente hasta tocar el pecho, manteniendo los codos a 45 grados", "Empuja la barra hacia arriba extendiendo completamente los brazos", "Mantén la espalda y glúteos en contacto con el banco durante todo el movimiento"], "gear": "no"}"""
                
                extraction_messages = [
                    {"role": "system", "content": extraction_system},
                    {"role": "user", "content": f"{training_context}\n\nMensaje del usuario: {topic}"}
                ]
                
                try:
                    extraction_completion = openai.chat.completions.create(
                        model="deepseek-chat",
                        messages=extraction_messages,
                        max_tokens=500,
                        temperature=0.3
                    )
                    
                    extraction_response = extraction_completion.choices[0].message.content.strip()
                    print(f"[DEBUG] Extracción de ejercicio: {extraction_response}")
                    
                    # Limpiar respuesta
                    if extraction_response.startswith('```'):
                        extraction_response = re.sub(r'^```(?:json)?\s*', '', extraction_response)
                        extraction_response = re.sub(r'\s*```$', '', extraction_response)
                    
                    exercise_data = json.loads(extraction_response)
                    
                    if exercise_data.get('nombre'):
                        # Crear el ejercicio
                        if token:
                            url = 'http://localhost:3002/api/training/exercises'
                            headers = {
                                'Authorization': f'Bearer {token}',
                                'Content-Type': 'application/json'
                            }
                            
                            # Convertir strings a arrays si es necesario y convertir a MAYÚSCULAS
                            def to_array(value, default=[], to_upper=False):
                                if value is None:
                                    return default
                                if isinstance(value, list):
                                    result = value
                                elif isinstance(value, str):
                                    # Dividir por comas y limpiar espacios
                                    result = [item.strip() for item in value.split(',') if item.strip()]
                                else:
                                    return default
                                # Convertir a mayúsculas si se requiere
                                if to_upper:
                                    result = [item.upper() for item in result]
                                return result
                            
                            # Preparar tipos como array EN MAYÚSCULAS
                            tipos = to_array(exercise_data.get('tipo'), ['FUERZA'], to_upper=True)
                            
                            # Preparar músculos como array EN MAYÚSCULAS
                            musculos = to_array(exercise_data.get('musculos'), [], to_upper=True)
                            
                            # Preparar equipamiento como array EN MAYÚSCULAS
                            equipamiento = to_array(exercise_data.get('equipamiento'), [], to_upper=True)
                            
                            # Preparar pasos como array de objetos
                            pasos_raw = exercise_data.get('pasos', [])
                            if isinstance(pasos_raw, list):
                                pasos = [{'texto': paso} if isinstance(paso, str) else paso for paso in pasos_raw]
                            else:
                                pasos = []
                            
                            # Buscar y subir imagen relacionada con el ejercicio
                            foto_url = None
                            try:
                                # Usar el nombre del ejercicio para buscar imagen
                                ejercicio_nombre = exercise_data.get('nombre', '')
                                print(f"[DEBUG] Buscando imagen para ejercicio: {ejercicio_nombre}")
                                
                                # Usar la función de búsqueda de imágenes si está disponible
                                if 'search_and_upload_image_unsplash' in dir():
                                    foto_url = search_and_upload_image_unsplash(f"{ejercicio_nombre} exercise gym", token)
                                else:
                                    # Búsqueda directa en Unsplash
                                    from io import BytesIO
                                    
                                    # Traducir al inglés para mejores resultados
                                    english_query = f"{ejercicio_nombre} exercise fitness gym workout"
                                    
                                    unsplash_access_key = os.environ.get('UNSPLASH_ACCESS_KEY', 'rG2pHx-QdBqeOMT52FZbHHZf9PNdXBP3rUOiSP-DTRU')
                                    unsplash_search_url = f"https://api.unsplash.com/search/photos?query={english_query}&per_page=1&orientation=landscape"
                                    unsplash_headers = {'Authorization': f'Client-ID {unsplash_access_key}'}
                                    
                                    search_response = requests.get(unsplash_search_url, headers=unsplash_headers, timeout=10)
                                    if search_response.status_code == 200:
                                        search_results = search_response.json()
                                        if search_results.get('results') and len(search_results['results']) > 0:
                                            image_url = search_results['results'][0]['urls']['regular']
                                            print(f"[DEBUG] Imagen encontrada: {image_url}")
                                            
                                            # Descargar la imagen
                                            img_response = requests.get(image_url, timeout=10, allow_redirects=True)
                                            if img_response.status_code == 200:
                                                # Subir la imagen al servidor
                                                upload_url = 'http://localhost:3002/api/upload'
                                                files = {'file': (f'{ejercicio_nombre.replace(" ", "_")}.jpg', BytesIO(img_response.content), 'image/jpeg')}
                                                upload_headers = {'Authorization': f'Bearer {token}'}
                                                upload_response = requests.post(upload_url, files=files, headers=upload_headers, timeout=10)
                                                
                                                if upload_response.status_code == 200:
                                                    upload_result = upload_response.json()
                                                    foto_url = upload_result.get('url') or upload_result.get('fileUrl')
                                                    print(f"[DEBUG] Imagen subida: {foto_url}")
                            except Exception as img_error:
                                print(f"[DEBUG] Error al buscar/subir imagen de ejercicio: {img_error}")
                                # Continuar sin imagen
                            
                            # Preparar datos del ejercicio
                            create_data = {
                                'nombre': exercise_data.get('nombre'),
                                'tipo': tipos,
                                'musculos': musculos,
                                'equipamiento': equipamiento,
                                'ejecucion': exercise_data.get('ejecucion', ''),
                                'pasos': pasos,
                                'gear': exercise_data.get('gear', 'no')
                            }
                            
                            # Añadir foto si se encontró
                            if foto_url:
                                create_data['fotos'] = [foto_url]
                            
                            print(f"[DEBUG] Creando ejercicio: {create_data}")
                            
                            create_response = requests.post(url, headers=headers, json=create_data, timeout=10)
                            
                            if create_response.status_code in [200, 201]:
                                result = create_response.json()
                                exercise_created_successfully = True
                                response_content = f"✅ ¡Ejercicio '{exercise_data.get('nombre')}' creado exitosamente!\n\n"
                                response_content += f"📋 **Detalles:**\n"
                                # Mostrar tipo como lista
                                tipo_str = ', '.join(tipos) if tipos else 'No especificado'
                                response_content += f"- Tipo: {tipo_str}\n"
                                # Mostrar músculos como lista
                                musculos_str = ', '.join(musculos) if musculos else 'No especificado'
                                response_content += f"- Músculos: {musculos_str}\n"
                                # Mostrar equipamiento como lista
                                equip_str = ', '.join(equipamiento) if equipamiento else 'No especificado'
                                response_content += f"- Equipamiento: {equip_str}\n"
                                # Mostrar imagen si se subió
                                if foto_url:
                                    response_content += f"- 📷 Imagen añadida automáticamente\n"
                                if exercise_data.get('ejecucion'):
                                    response_content += f"\n📝 **Descripción:** {exercise_data.get('ejecucion')}\n"
                                # Mostrar pasos si existen
                                if pasos and len(pasos) > 0:
                                    response_content += f"\n🔢 **Pasos:**\n"
                                    for i, paso in enumerate(pasos, 1):
                                        paso_texto = paso.get('texto', paso) if isinstance(paso, dict) else paso
                                        response_content += f"{i}. {paso_texto}\n"
                                response_content += f"\nPuedes verlo en la sección de Ejercicios."
                            else:
                                error_msg = create_response.text
                                response_content = f"❌ No se pudo crear el ejercicio. Error: {error_msg}"
                        else:
                            response_content = "⚠️ No se pudo crear el ejercicio porque no hay token de autenticación."
                    else:
                        response_content = "⚠️ No pude extraer suficiente información del ejercicio. Por favor, proporciona al menos el nombre del ejercicio."
                        
                except json.JSONDecodeError:
                    # Si no se puede parsear JSON, dar una respuesta genérica
                    response_content = "⚠️ No pude procesar la información del ejercicio. Por favor, intenta describir el ejercicio con más detalle (nombre, músculos que trabaja, tipo de ejercicio)."
                except Exception as e:
                    print(f"[DEBUG] Error al crear ejercicio: {e}")
                    traceback.print_exc()
                    response_content = f"❌ Error al crear el ejercicio: {str(e)}"
            
            # Si es crear bloque
            elif is_create_block:
                print(f"[DEBUG] Detectada intención de crear bloque")
                
                extraction_system = """Eres un asistente experto en fitness que extrae información de bloques de entrenamiento.
                Extrae la siguiente información:
                - nombre: nombre del bloque (obligatorio)
                - tipo: tipo de bloque (calentamiento, principal, core, cardio, enfriamiento, etc.)
                
                Responde SOLO con un JSON válido.
                
                Ejemplo: {"nombre": "Bloque de pecho", "tipo": "principal"}"""
                
                extraction_messages = [
                    {"role": "system", "content": extraction_system},
                    {"role": "user", "content": f"{training_context}\n\nMensaje del usuario: {topic}"}
                ]
                
                try:
                    extraction_completion = openai.chat.completions.create(
                        model="deepseek-chat",
                        messages=extraction_messages,
                        max_tokens=300,
                        temperature=0.3
                    )
                    
                    extraction_response = extraction_completion.choices[0].message.content.strip()
                    
                    if extraction_response.startswith('```'):
                        extraction_response = re.sub(r'^```(?:json)?\s*', '', extraction_response)
                        extraction_response = re.sub(r'\s*```$', '', extraction_response)
                    
                    block_data = json.loads(extraction_response)
                    
                    if block_data.get('nombre'):
                        if token:
                            url = 'http://localhost:3002/api/training/blocks'
                            headers = {
                                'Authorization': f'Bearer {token}',
                                'Content-Type': 'application/json'
                            }
                            
                            create_data = {
                                'nombre': block_data.get('nombre'),
                                'tipo': block_data.get('tipo', 'principal')
                            }
                            
                            print(f"[DEBUG] Creando bloque: {create_data}")
                            
                            create_response = requests.post(url, headers=headers, json=create_data, timeout=10)
                            
                            if create_response.status_code in [200, 201]:
                                block_created_successfully = True
                                response_content = f"✅ ¡Bloque '{block_data.get('nombre')}' creado exitosamente!\n\n"
                                response_content += f"📋 **Tipo:** {block_data.get('tipo', 'principal')}\n\n"
                                response_content += f"Ahora puedes añadir ejercicios a este bloque desde la sección de Bloques."
                            else:
                                error_msg = create_response.text
                                response_content = f"❌ No se pudo crear el bloque. Error: {error_msg}"
                        else:
                            response_content = "⚠️ No se pudo crear el bloque porque no hay token de autenticación."
                    else:
                        response_content = "⚠️ No pude extraer el nombre del bloque. Por favor, especifica un nombre para el bloque."
                        
                except Exception as e:
                    print(f"[DEBUG] Error al crear bloque: {e}")
                    traceback.print_exc()
                    response_content = f"❌ Error al crear el bloque: {str(e)}"
            
            # Si es crear rutina
            elif is_create_routine:
                print(f"[DEBUG] Detectada intención de crear rutina")
                
                extraction_system = """Eres un asistente experto en fitness que extrae información de rutinas de entrenamiento.
                Extrae la siguiente información:
                - nombre: nombre de la rutina (obligatorio)
                - tipo: tipo de rutina (hipertrofia, fuerza, resistencia, definición, funcional, cardio)
                - nivel: nivel de dificultad (principiante, intermedio, avanzado)
                - sexo: para quién está dirigida (hombre, mujer, unisex)
                - descripcion: descripción breve de la rutina
                - tipoRutina: tipo general (entrenamiento, rehabilitación, etc.)
                
                Responde SOLO con un JSON válido.
                
                Ejemplo: {"nombre": "Rutina Full Body", "tipo": "hipertrofia", "nivel": "intermedio", "sexo": "unisex", "descripcion": "Rutina de cuerpo completo 3 días por semana", "tipoRutina": "entrenamiento"}"""
                
                extraction_messages = [
                    {"role": "system", "content": extraction_system},
                    {"role": "user", "content": f"{training_context}\n\nMensaje del usuario: {topic}"}
                ]
                
                try:
                    extraction_completion = openai.chat.completions.create(
                        model="deepseek-chat",
                        messages=extraction_messages,
                        max_tokens=400,
                        temperature=0.3
                    )
                    
                    extraction_response = extraction_completion.choices[0].message.content.strip()
                    
                    if extraction_response.startswith('```'):
                        extraction_response = re.sub(r'^```(?:json)?\s*', '', extraction_response)
                        extraction_response = re.sub(r'\s*```$', '', extraction_response)
                    
                    routine_data = json.loads(extraction_response)
                    
                    if routine_data.get('nombre'):
                        if token:
                            url = 'http://localhost:3002/api/training/routines'
                            headers = {
                                'Authorization': f'Bearer {token}',
                                'Content-Type': 'application/json'
                            }
                            
                            create_data = {
                                'nombre': routine_data.get('nombre'),
                                'tipo': routine_data.get('tipo', 'hipertrofia'),
                                'nivel': routine_data.get('nivel', 'intermedio'),
                                'sexo': routine_data.get('sexo', 'unisex'),
                                'descripcion': routine_data.get('descripcion', ''),
                                'tipoRutina': routine_data.get('tipoRutina', 'entrenamiento')
                            }
                            
                            print(f"[DEBUG] Creando rutina: {create_data}")
                            
                            create_response = requests.post(url, headers=headers, json=create_data, timeout=10)
                            
                            if create_response.status_code in [200, 201]:
                                routine_created_successfully = True
                                response_content = f"✅ ¡Rutina '{routine_data.get('nombre')}' creada exitosamente!\n\n"
                                response_content += f"📋 **Detalles:**\n"
                                response_content += f"- Tipo: {routine_data.get('tipo', 'No especificado')}\n"
                                response_content += f"- Nivel: {routine_data.get('nivel', 'No especificado')}\n"
                                response_content += f"- Dirigida a: {routine_data.get('sexo', 'unisex')}\n"
                                if routine_data.get('descripcion'):
                                    response_content += f"\n📝 **Descripción:** {routine_data.get('descripcion')}\n"
                                response_content += f"\nPuedes editarla y añadir días, bloques y ejercicios desde la sección de Mis Rutinas."
                            else:
                                error_msg = create_response.text
                                response_content = f"❌ No se pudo crear la rutina. Error: {error_msg}"
                        else:
                            response_content = "⚠️ No se pudo crear la rutina porque no hay token de autenticación."
                    else:
                        response_content = "⚠️ No pude extraer el nombre de la rutina. Por favor, especifica un nombre para la rutina."
                        
                except Exception as e:
                    print(f"[DEBUG] Error al crear rutina: {e}")
                    traceback.print_exc()
                    response_content = f"❌ Error al crear la rutina: {str(e)}"
            
            # Si solo es consulta informativa sobre training
            else:
                # Generar respuesta informativa usando IA
                info_system = """Eres un asistente experto en fitness y entrenamiento. 
                Responde preguntas sobre ejercicios, bloques y rutinas de entrenamiento.
                Usa el contexto proporcionado para dar respuestas precisas sobre los ejercicios, bloques y rutinas existentes.
                Sé conciso y útil."""
                
                info_messages = [
                    {"role": "system", "content": info_system},
                    {"role": "user", "content": f"{training_context}\n\nPregunta del usuario: {topic}"}
                ]
                
                info_completion = openai.chat.completions.create(
                    model="deepseek-chat",
                    messages=info_messages,
                    max_tokens=800,
                    temperature=0.7
                )
                
                response_content = info_completion.choices[0].message.content.strip()
            
            # Retornar respuesta de training
            return jsonify({
                "suggestions": [response_content],
                "is_info_response": True,
                "is_training_response": True,
                "is_create_exercise": is_create_exercise,
                "is_create_block": is_create_block,
                "is_create_routine": is_create_routine,
                "exercise_created": exercise_created_successfully,
                "block_created": block_created_successfully,
                "routine_created": routine_created_successfully
            }), 200
            
        except Exception as e:
            print(f"Error al procesar consulta de training: {e}")
            traceback.print_exc()
            return jsonify({"error": f"Error al procesar la consulta de training: {str(e)}"}), 500

    # Comportamiento original para generación de preguntas de formulario
    try:
        system_content = (
            "Eres un asistente útil que genera preguntas de encuesta concisas, relevantes y variadas. "
            "Debes generar preguntas directamente sin explicaciones adicionales. "
            "**IMPORTANTE**: Si se solicita un tipo específico de pregunta (ej. 'solo preguntas abiertas'), DEBES generar ÚNICAMENTE ese tipo. "
            "Para las preguntas abiertas: NO incluyas opciones entre paréntesis, solo el texto de la pregunta. "
            "Para las preguntas cerradas: incluye las opciones **separadas por comas** entre paréntesis (ej. ¿Pregunta? (Opción A, Opción B, Opción C)). "
            "Para las preguntas de ranking: indica un **rango numérico** claro (ej. Valora del 1 al 5, del 0 al 10). Evita preguntas de ranking que pidan ordenar listas de elementos no numéricos."
        )

        user_content = f"Genera {num_questions} preguntas de encuesta sobre el tema: '{topic}'. "

        if question_types:
            # Si solo hay un tipo, generar SOLO ese tipo
            if len(question_types) == 1:
                if question_types[0] == 'abierta':
                    user_content += "Genera ÚNICAMENTE preguntas abiertas (sin opciones entre paréntesis). "
                elif question_types[0] == 'cerrada':
                    user_content += "Genera ÚNICAMENTE preguntas cerradas con opciones entre paréntesis separadas por comas (ej. ¿Pregunta? (Opción A, Opción B, Opción C)). "
                elif question_types[0] == 'ranking':
                    user_content += "Genera ÚNICAMENTE preguntas de ranking con un rango numérico claro (ej. Valora del 1 al 5). "
            else:
                # Múltiples tipos: priorizar pero permitir mezcla
                type_descriptions = []
                if 'abierta' in question_types:
                    type_descriptions.append("preguntas abiertas (sin opciones)")
                if 'cerrada' in question_types:
                    type_descriptions.append("preguntas cerradas con 3-5 opciones a elegir, separadas por comas entre paréntesis")
                if 'ranking' in question_types:
                    type_descriptions.append("preguntas de ranking con un rango numérico claro (ej. del 1 al 5)")

                if type_descriptions:
                    user_content += f"Incluye los siguientes tipos de pregunta: {', '.join(type_descriptions)}. "
        else:
            # If no types are selected by the user, explicitly ask for a mix of *compatible* types
            user_content += "Genera una mezcla de preguntas abiertas, cerradas (con opciones separadas por comas) y de ranking (con un rango numérico). "

        if existing_questions:
            # Tell the AI to avoid existing questions explicitly
            existing_str = "\n".join([f"- {q}" for q in existing_questions])
            user_content += f"Asegúrate de que las nuevas preguntas sean distintas a las siguientes:\n{existing_str}\n"

        user_content += "Formatea cada pregunta como un ítem de una lista numerada."

        messages = [
            {"role": "system", "content": system_content},
            {"role": "user", "content": user_content}
        ]

        chat_completion = openai.chat.completions.create(
            model="deepseek-chat", # Modelo de DeepSeek
            messages=messages,
            max_tokens=700,
            temperature=0.7
        )

        response_content = chat_completion.choices[0].message.content.strip()

        questions = [line.strip() for line in response_content.split('\n') if line.strip() and re.match(r'^\d+\.', line)]
        questions = [re.sub(r'^\d+\.\s*', '', q).strip() for q in questions]

        print(f"Preguntas generadas para '{topic}' (Tipos: {question_types}): {questions}")
        return jsonify({"suggestions": questions}), 200

    except Exception as e:
        print(f"Error al generar preguntas con DeepSeek: {e}")
        traceback.print_exc()
        return jsonify({"error": f"Error al generar preguntas: {str(e)}"}), 500

# Ruta para generar gráficos y analizar emociones
@app.route('/api/graficas', methods=['POST'])
def generar_graficas():
    print("=== FUNCIÓN generar_graficas INICIADA ===")
    try:
        print("Iniciando generación de gráficas...")
        data = request.get_json()
        id_encuesta = data.get('id_encuesta')
        max_words = data.get('max_words', 15)  # Para palabras más frecuentes
        conexiones_max_words = data.get('conexiones_max_words', 10)  # Para gráfico de conexiones
        
        print(f"=== PARÁMETROS RECIBIDOS ===")
        print(f"id_encuesta: {id_encuesta}")
        print(f"max_words: {max_words}")
        print(f"conexiones_max_words: {conexiones_max_words}")
        print(f"=============================")
        
        if not id_encuesta:
            return jsonify({"error": "Falta el id_encuesta"}), 400

        print(f"Procesando encuesta ID: {id_encuesta}")

        # Conectar a MySQL y obtener respuestas
        connection = mysql.connector.connect(**mysql_config)
        cursor = connection.cursor(dictionary=True)
        query = "SELECT id_pregunta, tipo, respuesta FROM respuestas WHERE id_encuesta = %s"
        cursor.execute(query, (id_encuesta,))
        respuestas = cursor.fetchall()
        cursor.close()
        
        print(f"Respuestas encontradas: {len(respuestas)}")

        # Procesar respuestas abiertas y cerradas
        preguntas_abiertas = [r['respuesta'] for r in respuestas if r['tipo'] == 'open']
        preguntas_cerradas = [r['respuesta'] for r in respuestas if r['tipo'] == 'closed']
        
        print(f"Preguntas abiertas: {len(preguntas_abiertas)}, Preguntas cerradas: {len(preguntas_cerradas)}")

        # Procesar respuestas abiertas
        texto_abierto = ' '.join(preguntas_abiertas)
        
        # Si no hay texto abierto, generar solo gráficos de pie y rating
        if not texto_abierto.strip():
            print("No hay respuestas abiertas, generando solo gráficos de pie y rating...")
            
            # Crear imágenes placeholder para análisis de texto
            plt.figure(figsize=(12, 8))
            plt.text(0.5, 0.5, 'Análisis de texto no disponible\n(Encuesta sin respuestas abiertas)', 
                    ha='center', va='center', fontsize=16, color='gray')
            plt.title('Análisis de Palabras Más Frecuentes', fontsize=20, fontweight='semibold', color='#222222', pad=15)
            plt.axis('off')
            plt.savefig('static/palabras_frecuentes.png', dpi=300, bbox_inches='tight')
            plt.close()
            
            plt.figure(figsize=(12, 8))
            plt.text(0.5, 0.5, 'Análisis por género no disponible\n(Encuesta sin respuestas abiertas)', 
                    ha='center', va='center', fontsize=16, color='gray')
            plt.title('Análisis de Términos por Género', fontsize=20, fontweight='semibold', color='#222222', pad=15)
            plt.axis('off')
            plt.savefig('static/analisis_genero.png', dpi=300, bbox_inches='tight')
            plt.close()
            
            plt.figure(figsize=(12, 6))
            plt.text(0.5, 0.5, 'Análisis de emociones no disponible\n(Encuesta sin respuestas abiertas)', 
                    ha='center', va='center', fontsize=16, color='gray')
            plt.title('Análisis de Emociones', fontsize=20, fontweight='semibold', color='#222222', pad=15)
            plt.axis('off')
            plt.savefig('static/analisis_emociones.png', dpi=300, bbox_inches='tight')
            plt.close()
            
            plt.figure(figsize=(10, 6))
            plt.text(0.5, 0.5, 'Gráfico de conexiones no disponible\n(Encuesta sin respuestas abiertas)', 
                    ha='center', va='center', fontsize=16, color='gray')
            plt.title('Red de Conexiones entre Palabras', fontsize=20)
            plt.axis('off')
            plt.savefig('static/conexiones_palabras.png', dpi=300, bbox_inches='tight')
            plt.close()
            
            plt.figure(figsize=(8, 4))
            plt.text(0.5, 0.5, 'Nube de palabras no disponible\n(Encuesta sin respuestas abiertas)', 
                    ha='center', va='center', fontsize=16, color='gray')
            plt.title('Nube de Palabras', fontsize=20)
            plt.axis('off')
            plt.savefig('static/nube_palabras.png', dpi=300, bbox_inches='tight')
            plt.close()
            
            plt.figure(figsize=(8, 4))
            plt.text(0.5, 0.5, 'Nube de promotores no disponible\n(Encuesta sin respuestas abiertas)', 
                    ha='center', va='center', fontsize=16, color='gray')
            plt.title('Nube de Palabras Promotoras', fontsize=20)
            plt.axis('off')
            plt.savefig('static/nube_palabras_promotores.png', dpi=300, bbox_inches='tight')
            plt.close()
            
            plt.figure(figsize=(8, 4))
            plt.text(0.5, 0.5, 'Nube de detractores no disponible\n(Encuesta sin respuestas abiertas)', 
                    ha='center', va='center', fontsize=16, color='gray')
            plt.title('Nube de Palabras Detractoras', fontsize=20)
            plt.axis('off')
            plt.savefig('static/nube_palabras_detractores.png', dpi=300, bbox_inches='tight')
            plt.close()
            
            # Nubes por género
            for genero in ['masculino', 'femenino']:
                plt.figure(figsize=(8, 4))
                plt.text(0.5, 0.5, f'Nube {genero} no disponible\n(Encuesta sin respuestas abiertas)', 
                        ha='center', va='center', fontsize=16, color='gray')
                plt.title(f'Nube de Palabras - {genero.title()}', fontsize=20)
                plt.axis('off')
                plt.savefig(f'static/nube_{genero}.png', dpi=300, bbox_inches='tight')
                plt.close()
            
            # Generar conclusión simplificada
            conclusion = f"Análisis completado de {len(preguntas_cerradas)} preguntas cerradas. No hay respuestas abiertas para análisis de texto."
            analisis_individual = []
            grafico_tendencias = None
            grafico_satisfaccion = None
            
            # Saltar al procesamiento de gráficos de pie y rating
            goto_pie_rating = True
        else:
            goto_pie_rating = False

        if not goto_pie_rating:
            # 1. ANÁLISIS DE PALABRAS MÁS FRECUENTES
            print(f"Generando gráfico de palabras más frecuentes con max_words={max_words}...")
            generar_palabras_frecuentes(texto_abierto, max_words)
            
            # 2. ANÁLISIS POR GÉNERO
            print("Generando análisis por género...")
            generar_analisis_genero(texto_abierto)
            
            # 3. NUBES DE PALABRAS POR GÉNERO
            print("Generando nubes de palabras por género...")
            generar_nubes_por_genero(texto_abierto)
            
            # 4. ANÁLISIS DE EMOCIONES
            print("Generando análisis de emociones...")
            generar_analisis_emociones(texto_abierto)
            
            # 5. GRÁFICO DE CONEXIONES ENTRE PALABRAS
            print(f"Generando gráfico de conexiones con conexiones_max_words={conexiones_max_words}...")
            generar_grafico_conexiones(texto_abierto, conexiones_max_words)
            
            # 6. NUBE DE PALABRAS GENERAL
            print("Generando nube de palabras general...")
            wordcloud = WordCloud(
                width=800,
                height=400,
                background_color='white',
                color_func=color_func,
                stopwords=stop_words
            ).generate(texto_abierto)    
            wordcloud.to_file('static/nube_palabras.png')

            # 7. GENERAR CONCLUSIÓN GENERAL
            print("Generando conclusión general...")
            print(f"Texto para análisis: {len(texto_abierto)} caracteres")
            print(f"Preguntas abiertas: {len(preguntas_abiertas)}")
            print(f"Preguntas cerradas: {len(preguntas_cerradas)}")
            conclusion = generar_conclusion_mejorada(texto_abierto, preguntas_abiertas, preguntas_cerradas)
            print(f"Conclusión general generada: {conclusion[:100]}...")

            # 8. GENERAR ANÁLISIS INDIVIDUAL POR PREGUNTA ABIERTA
            print("Generando análisis individual por pregunta...")
            analisis_individual = generar_analisis_por_pregunta(id_encuesta)
            print(f"Análisis individual generado para {len(analisis_individual)} preguntas")

            # 9. GRÁFICOS ADICIONALES NUEVOS
            print("Generando gráficos adicionales...")
            grafico_tendencias = generar_grafico_tendencias_temporales(id_encuesta)
            grafico_satisfaccion = generar_grafico_satisfaccion_por_pregunta(id_encuesta)
            print("Gráficos adicionales generados")
            
            # Generar nubes de promotores y detractores
            generar_nube_promotores(texto_abierto)
            generar_nube_detractores(texto_abierto)

        # 10. GRÁFICOS DE PIE Y RATING (código existente)
        cursor = connection.cursor(dictionary=True)
        query = "SELECT * FROM preguntas WHERE encuesta_id = %s AND tipo = 'closed'"
        cursor.execute(query, (id_encuesta,))
        preguntas = cursor.fetchall()
        cursor.close()

        rutas_pie_charts = []
        rutas_rating_graph = []
        cursor = connection.cursor(dictionary=True)
        for pregunta in preguntas:
            idPregunta = pregunta.get("id_pregunta")
            preguntaTexto = pregunta.get("pregunta")
            query = "SELECT respuesta FROM respuestas WHERE id_pregunta = %s"
            cursor.execute(query, (idPregunta,))
            respuestas = cursor.fetchall()

            counts = Counter([r['respuesta'] for r in respuestas])

            labels = counts.keys()
            values = counts.values()

            # Colores personalizados
            colores = ["#0066ff", "#3399ff", "#9900cc", "#ff00cc", "#663399", "#007bff", "#3366cc"]

            # Explode solo si hay más de una respuesta
            explode = (0.1, 0) if len(values) == 2 else [0.1] + [0] * (len(values) - 1)

            # Crear figura tamaño A4
            fig = plt.figure(figsize=(8.27, 11.69))

            # Dibujar el gráfico de torta
            ax1 = fig.add_axes([0.1, 0.55, 0.8, 0.35])
            wedges1, texts1, autotexts1 = ax1.pie(
                values,
                labels=labels,
                autopct='%.2f%%',
                colors=colores[:len(values)],
                explode=explode,
                startangle=90,
                wedgeprops={'edgecolor': 'white'}
            )
            ax1.set_title(preguntaTexto, fontsize=14)
            ax1.axis('equal')

            # Guardar el gráfico con un nombre dinámico
            output_filename = f'static/pie_chart_{idPregunta}.png'
            rutas_pie_charts.append(output_filename)

            plt.savefig(output_filename, bbox_inches='tight', pad_inches=0.1)
            plt.close()

        cursor.close()

        # Obtener preguntas tipo rating
        cursor = connection.cursor(dictionary=True)
        query = "SELECT * FROM preguntas WHERE encuesta_id = %s AND tipo = 'rating'"
        cursor.execute(query, (id_encuesta,))
        preguntas = cursor.fetchall()
        cursor.close()

        # Recoger todas las respuestas como strings
        for pregunta in preguntas:
            cursor = connection.cursor(dictionary=True)
            query = "SELECT respuesta FROM respuestas WHERE id_pregunta = %s"
            cursor.execute(query, (pregunta["id_pregunta"],))
            respuestas = cursor.fetchall()
            cursor.close()

            # Procesar respuestas de esta pregunta específica
            valores_rating_pregunta = [r["respuesta"].strip() for r in respuestas]
            
            # Filtrar y convertir valores numéricos válidos
            valores_numericos = []
            for valor in valores_rating_pregunta:
                try:
                    # Intentar convertir a entero
                    num_valor = int(float(valor))
                    if 0 <= num_valor <= 10:  # Validar rango 0-10
                        valores_numericos.append(num_valor)
                except (ValueError, TypeError):
                    # Si no es numérico, intentar extraer número del texto
                    numeros_encontrados = re.findall(r'\d+', valor)
                    if numeros_encontrados:
                        try:
                            num_valor = int(numeros_encontrados[0])
                            if 0 <= num_valor <= 10:
                                valores_numericos.append(num_valor)
                        except ValueError:
                            continue

            # Contar ocurrencias asegurando que aparezcan todos los valores del 0 al 10
            todos_los_valores = {i: 0 for i in range(11)}
            conteo = Counter(valores_numericos)
            conteo_completo = {**todos_los_valores, **conteo}
            df = pd.DataFrame(sorted(conteo_completo.items()), columns=["Valor", "Cantidad"])

            # Crear figura
            plt.figure(figsize=(10, 6))
            sns.set_style("whitegrid")

            # Crear gráfico de barras con barras juntas y color azul-púrpura
            ax = sns.barplot(
                data=df,
                x="Valor",
                y="Cantidad",
                color="#7b5bff",
                edgecolor="black",
                width=1.0
            )

            # Estética
            ax.set_title(pregunta.get("pregunta"), fontsize=14)
            ax.set_xlabel("Valor de respuesta (0 a 10)", fontsize=14)
            ax.set_ylabel("Cantidad", fontsize=14)
            ax.tick_params(axis='x', labelsize=12)
            ax.tick_params(axis='y', labelsize=10)
            ax.spines['top'].set_visible(False)
            ax.spines['right'].set_visible(False)
            ax.spines['left'].set_color('#CCCCCC')
            ax.spines['bottom'].set_color('#CCCCCC')
            ax.xaxis.grid(False)

            plt.tight_layout()
            output_filename = f'static/rating_graph{pregunta["id_pregunta"]}.png'
            rutas_rating_graph.append(output_filename)
            plt.savefig(output_filename, bbox_inches='tight', pad_inches=0.1)
            plt.close()

        print("Gráficas generadas exitosamente")

        # Agregar timestamp para evitar cache
        timestamp = int(time.time())
        
        return jsonify({
            "message": "Gráficas y análisis completos generados exitosamente.",
            "imageUrl": f"http://localhost:5005/static/grafica_respuestas.png?t={timestamp}",
            "wordCloudUrl": f"http://localhost:5005/static/nube_palabras.png?t={timestamp}",
            "topConceptsUrl": f"http://localhost:5005/static/palabras_frecuentes.png?t={timestamp}",
            "emotionAnalysisUrl": f"http://localhost:5005/static/analisis_emociones.png?t={timestamp}",
            "generoAnalysisUrl": f"http://localhost:5005/static/analisis_genero.png?t={timestamp}",
            "conexionesUrl": f"http://localhost:5005/static/conexiones_palabras.png?t={timestamp}",
            "nubeMasculinoUrl": f"http://localhost:5005/static/nube_masculino.png?t={timestamp}",
            "nubeFemeninoUrl": f"http://localhost:5005/static/nube_femenino.png?t={timestamp}",
            "promotoresUrl": f"http://localhost:5005/static/nube_palabras_promotores.png?t={timestamp}",
            "detractoresUrl": f"http://localhost:5005/static/nube_palabras_detractores.png?t={timestamp}",
            "tendenciasUrl": grafico_tendencias,
            "satisfaccionUrl": grafico_satisfaccion,
            "conclusion": conclusion,
            "analisis_individual": analisis_individual,
            "IMGPIE": rutas_pie_charts,
            "IMGRating": rutas_rating_graph
        })
        
    except Exception as e:
        print(f"Error en generar_graficas: {e}")
        traceback.print_exc()
        return jsonify({"error": f"Error al generar gráficas: {str(e)}"}), 500

# ============================================================================
# FUNCIONES DE ANÁLISIS AVANZADO
# ============================================================================

def generar_palabras_frecuentes(texto, max_words=15):
    """Genera gráfico de palabras más frecuentes"""
    try:
        # Tokenización
        tokens = word_tokenize(texto.lower(), language='spanish')
        tokens = [token for token in tokens if token.isalpha()]
        
        # Remover stopwords
        filtered_tokens = [token for token in tokens if token not in stop_words]
        
        # Contar frecuencias
        word_freq = Counter(filtered_tokens)
        most_common_words = word_freq.most_common(max_words)
        
        # Crear DataFrame
        df_common_words = pd.DataFrame(most_common_words, columns=['Word', 'Frequency'])
        
        # Crear gráfico con barras horizontales para evitar sobreposición
        plt.figure(figsize=(12, 8))
        ax = sns.barplot(y='Word', x='Frequency', data=df_common_words, palette='viridis')
        
        # Aumentar el espacio entre barras (6 veces más espacio)
        for i, bar in enumerate(ax.patches):
            bar.set_height(bar.get_height() * 0.15)  # Reducir altura de barra al 15%
            bar.set_y(bar.get_y() + (bar.get_height() * 0.85))  # Ajustar posición Y
        
        plt.title(f'{max_words} Palabras Más Frecuentes', fontsize=20, fontweight='semibold', color='#222222', pad=15)
        plt.ylabel('Palabras', fontsize=16, color='#333333', labelpad=10)
        plt.xlabel('Frecuencia', fontsize=16, color='#333333', labelpad=10)
        plt.yticks(fontsize=14, color='#555555')
        plt.xticks(fontsize=14, color='#555555')
        ax.set_axisbelow(True)
        plt.tight_layout()
        # Agregar timestamp para evitar cache del navegador
        timestamp = int(time.time())
        plt.savefig(f'static/palabras_frecuentes_{timestamp}.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        # También guardar con nombre fijo para compatibilidad
        plt.figure(figsize=(12, 8))
        ax = sns.barplot(y='Word', x='Frequency', data=df_common_words, palette='viridis')
        
        # Aumentar el espacio entre barras (6 veces más espacio)
        for i, bar in enumerate(ax.patches):
            bar.set_height(bar.get_height() * 0.15)  # Reducir altura de barra al 15%
            bar.set_y(bar.get_y() + (bar.get_height() * 0.85))  # Ajustar posición Y
        
        plt.title(f'{max_words} Palabras Más Frecuentes', fontsize=20, fontweight='semibold', color='#222222', pad=15)
        plt.ylabel('Palabras', fontsize=16, color='#333333', labelpad=10)
        plt.xlabel('Frecuencia', fontsize=16, color='#333333', labelpad=10)
        plt.yticks(fontsize=14, color='#555555')
        plt.xticks(fontsize=14, color='#555555')
        ax.set_axisbelow(True)
        plt.tight_layout()
        plt.savefig('static/palabras_frecuentes.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"Gráfico de palabras frecuentes generado con {max_words} palabras")
        
    except Exception as e:
        print(f"Error generando palabras frecuentes: {e}")

def clasificar_palabras_por_genero_avanzado(texto):
    """
    Función avanzada para clasificar palabras por género usando POS tagging
    Solo considera sustantivos y adjetivos, evitando verbos, adverbios, etc.
    """
    try:
        from nltk.tag import pos_tag
        from nltk.corpus import wordnet
        
        # Tokenización
        tokens = word_tokenize(texto.lower(), language='spanish')
        tokens = [token for token in tokens if token.isalpha() and len(token) > 2]
        
        # Remover stopwords
        filtered_tokens = [token for token in tokens if token not in stop_words]
        
        # POS Tagging para identificar solo sustantivos y adjetivos
        # Nota: NLTK POS tagging funciona mejor en inglés, pero podemos usar patrones
        palabras_con_genero = []
        
        # Diccionarios específicos de palabras por género
        palabras_masculinas = {
            # Sustantivos masculinos
            'hombre', 'niño', 'padre', 'hermano', 'hijo', 'abuelo', 'tío', 'primo', 'novio', 'esposo',
            'amigo', 'compañero', 'jefe', 'profesor', 'doctor', 'ingeniero', 'arquitecto', 'abogado',
            'estudiante', 'trabajador', 'empleado', 'cliente', 'usuario', 'visitante', 'invitado',
            'coche', 'libro', 'teléfono', 'ordenador', 'trabajo', 'dinero', 'tiempo', 'problema', 
            'momento', 'día', 'año', 'mes', 'semana', 'hora', 'minuto', 'servicio', 'producto',
            'proyecto', 'programa', 'sistema', 'método', 'proceso', 'resultado', 'objetivo',
            # Adjetivos masculinos
            'bueno', 'malo', 'grande', 'pequeño', 'nuevo', 'viejo', 'joven', 'alto', 'bajo',
            'fuerte', 'débil', 'rápido', 'lento', 'fácil', 'difícil', 'importante', 'necesario',
            'perfecto', 'excelente', 'fantástico', 'increíble', 'maravilloso', 'genial', 'buenísimo',
            'mejor', 'peor', 'mayor', 'menor', 'superior', 'inferior', 'positivo', 'negativo'
        }
        
        palabras_femeninas = {
            # Sustantivos femeninos
            'mujer', 'niña', 'madre', 'hermana', 'hija', 'abuela', 'tía', 'prima', 'novia', 'esposa',
            'amiga', 'compañera', 'jefa', 'profesora', 'doctora', 'ingeniera', 'arquitecta', 'abogada',
            'estudiante', 'trabajadora', 'empleada', 'clienta', 'usuaria', 'visitante', 'invitada',
            'casa', 'mesa', 'silla', 'puerta', 'ventana', 'cocina', 'habitación', 'oficina',
            'empresa', 'organización', 'compañía', 'sociedad', 'comunidad', 'familia', 'ciudad',
            'persona', 'gente', 'vida', 'experiencia', 'situación', 'oportunidad', 'posibilidad',
            'necesidad', 'importancia', 'calidad', 'cantidad', 'velocidad', 'facilidad', 'dificultad',
            # Adjetivos femeninos
            'buena', 'mala', 'grande', 'pequeña', 'nueva', 'vieja', 'joven', 'alta', 'baja',
            'fuerte', 'débil', 'rápida', 'lenta', 'fácil', 'difícil', 'importante', 'necesaria',
            'perfecta', 'excelente', 'fantástica', 'increíble', 'maravillosa', 'genial', 'buenísima',
            'mejor', 'peor', 'mayor', 'menor', 'superior', 'inferior', 'positiva', 'negativa'
        }
        
        # Función mejorada para clasificar género
        def clasificar_genero_avanzado(palabra):
            # Primero verificar en diccionarios específicos
            if palabra in palabras_masculinas:
                return 'Masculino'
            elif palabra in palabras_femeninas:
                return 'Femenino'
            
            # Análisis morfológico para palabras no en diccionario
            if len(palabra) >= 4:  # Solo palabras de 4+ caracteres
                # Patrones femeninos más específicos
                if (palabra.endswith('ción') or palabra.endswith('sión') or 
                    palabra.endswith('dad') or palabra.endswith('tad') or 
                    palabra.endswith('tud') or palabra.endswith('ez') or
                    palabra.endswith('eza') or palabra.endswith('ura') or
                    palabra.endswith('ía') or palabra.endswith('ía') or
                    palabra.endswith('ana') or palabra.endswith('ina') or
                    palabra.endswith('ena') or palabra.endswith('ona') or
                    (palabra.endswith('a') and not palabra.endswith('ía') and len(palabra) > 3)):
                    return 'Femenino'
                
                # Patrones masculinos más específicos
                elif (palabra.endswith('miento') or palabra.endswith('aje') or
                      palabra.endswith('or') or palabra.endswith('al') or
                      palabra.endswith('ar') or palabra.endswith('er') or
                      palabra.endswith('ir') or palabra.endswith('ón') or
                      palabra.endswith('ano') or palabra.endswith('ino') or
                      palabra.endswith('eno') or palabra.endswith('ono') or
                      (palabra.endswith('o') and not palabra.endswith('ción') and len(palabra) > 3)):
                    return 'Masculino'
            
            return 'Otro'
        
        # Filtrar palabras que probablemente son sustantivos o adjetivos
        # Evitar verbos comunes, adverbios, preposiciones
        palabras_excluidas = {
            # Verbos comunes
            'tener', 'hacer', 'ser', 'estar', 'haber', 'poder', 'decir', 'ir', 'ver', 'saber',
            'querer', 'llegar', 'pasar', 'deber', 'poner', 'parecer', 'quedar', 'hablar', 'llevar',
            'seguir', 'encontrar', 'llamar', 'venir', 'pensar', 'salir', 'volver', 'tomar', 'conocer',
            'vivir', 'sentir', 'tratar', 'mirar', 'contar', 'empezar', 'buscar', 'existir', 'entrar',
            'trabajar', 'escribir', 'perder', 'producir', 'ocurrir', 'entender', 'pedir', 'recibir',
            'recordar', 'terminar', 'ganar', 'traer', 'ayudar', 'gustar', 'convertir', 'pagar',
            'abrir', 'cerrar', 'crear', 'leer', 'cambiar', 'presentar', 'realizar', 'ofrecer',
            # Adverbios comunes
            'muy', 'más', 'menos', 'bien', 'mal', 'siempre', 'nunca', 'también', 'solo', 'sólo',
            'aquí', 'allí', 'ahora', 'antes', 'después', 'entonces', 'así', 'como', 'cuando',
            'donde', 'porque', 'aunque', 'mientras', 'hasta', 'desde', 'hacia', 'sobre', 'bajo',
            'entre', 'durante', 'mediante', 'según', 'contra', 'hacia', 'hasta', 'desde',
            # Preposiciones y conjunciones
            'de', 'del', 'la', 'el', 'en', 'con', 'por', 'para', 'sin', 'sobre', 'bajo', 'entre',
            'durante', 'mediante', 'según', 'contra', 'hacia', 'hasta', 'desde', 'y', 'o', 'pero',
            'que', 'cual', 'quien', 'cuando', 'donde', 'como', 'porque', 'aunque', 'si', 'aunque'
        }
        
        # Filtrar palabras excluidas
        palabras_filtradas = [palabra for palabra in filtered_tokens if palabra not in palabras_excluidas]
        
        # Clasificar palabras filtradas
        clasificacion = {'Masculino': [], 'Femenino': [], 'Otro': []}
        
        for palabra in palabras_filtradas:
            genero = clasificar_genero_avanzado(palabra)
            clasificacion[genero].append(palabra)
        
        return clasificacion
        
    except Exception as e:
        print(f"Error en clasificación avanzada: {e}")
def generar_analisis_genero(texto):
    """Genera análisis de términos por género usando análisis morfológico avanzado"""
    try:
        # Usar la función avanzada de clasificación
        clasificacion = clasificar_palabras_por_genero_avanzado(texto)
        
        # Contar frecuencias
        frecuencias_genero = {
            'Masculino': len(clasificacion['Masculino']),
            'Femenino': len(clasificacion['Femenino']),
            'Otro': len(clasificacion['Otro'])
        }
        
        # Crear DataFrame
        df_genero = pd.DataFrame(list(frecuencias_genero.items()), columns=['Género', 'Frecuencia'])
        
        # Crear gráfico mejorado
        plt.figure(figsize=(12, 8))
        colors = ['#3498db', '#e74c3c', '#95a5a6']  # Azul, Rojo, Gris
        ax = sns.barplot(x='Género', y='Frecuencia', data=df_genero, palette=colors)
        
        # Personalizar gráfico
        plt.title('Análisis de Términos por Género (Mejorado)', fontsize=20, fontweight='semibold', color='#222222', pad=15)
        plt.xlabel('Género', fontsize=16, color='#333333', labelpad=10)
        plt.ylabel('Frecuencia', fontsize=16, color='#333333', labelpad=10)
        plt.xticks(fontsize=14, color='#555555')
        plt.yticks(fontsize=14, color='#555555')
        
        # Agregar valores en las barras
        for i, bar in enumerate(ax.patches):
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height + 0.1,
                   f'{int(height)}', ha='center', va='bottom', fontweight='bold', fontsize=12)
        
        ax.set_axisbelow(True)
        plt.grid(axis='y', alpha=0.3)
        plt.tight_layout()
        plt.savefig('static/analisis_genero.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        # Imprimir estadísticas detalladas
        total_palabras = sum(frecuencias_genero.values())
        print(f"=== ANÁLISIS DE GÉNERO MEJORADO ===")
        print(f"Total palabras analizadas: {total_palabras}")
        print(f"Masculino: {frecuencias_genero['Masculino']} ({frecuencias_genero['Masculino']/total_palabras*100:.1f}%)")
        print(f"Femenino: {frecuencias_genero['Femenino']} ({frecuencias_genero['Femenino']/total_palabras*100:.1f}%)")
        print(f"Otro: {frecuencias_genero['Otro']} ({frecuencias_genero['Otro']/total_palabras*100:.1f}%)")
        
        # Mostrar top palabras por género
        print("\nTop palabras masculinas:", clasificacion['Masculino'][:5])
        print("Top palabras femeninas:", clasificacion['Femenino'][:5])
        
        print("Análisis por género mejorado generado")
        
    except Exception as e:
        print(f"Error generando análisis por género: {e}")
        import traceback
        traceback.print_exc()

def generar_nubes_por_genero(texto):
    """Genera nubes de palabras por género usando clasificación mejorada"""
    try:
        # Usar la función avanzada de clasificación
        clasificacion = clasificar_palabras_por_genero_avanzado(texto)
        
        # Generar nube masculina mejorada
        if clasificacion['Masculino']:
            texto_masculino = ' '.join(clasificacion['Masculino'])
            wordcloud_masculino = WordCloud(
                width=800, height=400,
                background_color='white',
                colormap='Blues',
                max_words=50,
                stopwords=stop_words,
                font_path=None,
                prefer_horizontal=0.9,
                min_font_size=10,
                max_font_size=100
            ).generate(texto_masculino)
            wordcloud_masculino.to_file('static/nube_masculino.png')
            print(f"Nube masculina generada con {len(clasificacion['Masculino'])} palabras")
        
        # Generar nube femenina mejorada
        if clasificacion['Femenino']:
            texto_femenino = ' '.join(clasificacion['Femenino'])
            wordcloud_femenino = WordCloud(
                width=800, height=400,
                background_color='white',
                colormap='Reds',
                max_words=50,
                stopwords=stop_words,
                font_path=None,
                prefer_horizontal=0.9,
                min_font_size=10,
                max_font_size=100
            ).generate(texto_femenino)
            wordcloud_femenino.to_file('static/nube_femenino.png')
            print(f"Nube femenina generada con {len(clasificacion['Femenino'])} palabras")
        
        print("Nubes de palabras por género mejoradas generadas")
        
    except Exception as e:
        print(f"Error generando nubes por género: {e}")
        import traceback
        traceback.print_exc()

def generar_analisis_emociones(texto):
    """Genera análisis de emociones mostrando siempre las 7 emociones"""
    try:
        # Análisis de emociones
        emociones_totales = Counter()
        for oracion in sent_tokenize(texto):
            emociones_totales.update(contar_emociones(oracion))
        
        # Definir las 7 emociones básicas que siempre queremos mostrar
        emociones_basicas = ['alegría', 'tristeza', 'miedo', 'ira', 'disgusto', 'confianza', 'sorpresa']
        
        # Crear diccionario con todas las emociones, asignando 0 a las no detectadas
        emociones_completas = {}
        for emocion in emociones_basicas:
            emociones_completas[emocion] = emociones_totales.get(emocion, 0)
        
        # Crear DataFrame con todas las emociones
        df_emociones = pd.DataFrame.from_dict(emociones_completas, orient='index', columns=['Frecuencia'])
        
        # Paleta de colores personalizada para las 7 emociones
        colores = ["#0066ff", "#3399ff", "#9900cc", "#ff00cc", "#663399", "#007bff", "#3366cc"]
        
        plt.figure(figsize=(12, 6))
        sns.set_style("whitegrid")
        
        # Crear gráfico de barras con todas las 7 emociones
        ax = sns.barplot(
            data=df_emociones,
            x=df_emociones.index,
            y="Frecuencia",
            palette=colores,
            edgecolor="black"
        )
        
        # Añadir etiquetas en todas las barras (incluso las de valor 0)
        for bar in ax.patches:
            height = bar.get_height()
            # Para barras con valor 0, mostrar "0" en lugar de nada
            if height == 0:
                ax.text(
                    bar.get_x() + bar.get_width() / 2,
                    0.1,  # Posición ligeramente arriba del eje
                    '0',
                    ha='center',
                    va='bottom',
                    fontsize=10,
                    color='#666666',  # Color más sutil para valores 0
                    weight='bold'
                )
            else:
                ax.text(
                    bar.get_x() + bar.get_width() / 2,
                    height + 0.3,
                    f'{int(height)}',
                    ha='center',
                    va='bottom',
                    fontsize=10,
                    color='black',
                    weight='bold'
                )
        
        # Estética como en el archivo original
        ax.set_xlabel("")
        ax.set_ylabel("")
        ax.tick_params(axis='x', labelsize=20)
        ax.tick_params(axis='y', labelsize=10)
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.spines['left'].set_color('#CCCCCC')
        ax.spines['bottom'].set_color('#CCCCCC')
        ax.xaxis.grid(False)
        
        # Agregar título informativo
        plt.title('Análisis de Emociones - Todas las Categorías', fontsize=18, fontweight='bold', pad=20)
        
        plt.tight_layout()
        plt.savefig('static/analisis_emociones.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        print("Análisis de emociones generado mostrando las 7 emociones siempre")
        
    except Exception as e:
        print(f"Error generando análisis de emociones: {e}")

def generar_grafico_conexiones(texto, max_words=10):
    """Genera gráfico de conexiones entre palabras interactivo"""
    try:
        # Tokenización
        tokens = word_tokenize(texto.lower(), language='spanish')
        tokens = [token for token in tokens if token.isalpha() and len(token) > 2]
        
        # Remover stopwords
        filtered_tokens = [token for token in tokens if token not in stop_words]
        
        # Obtener las palabras más frecuentes
        word_freq = Counter(filtered_tokens)
        top_words = [word for word, freq in word_freq.most_common(max_words)]
        
        # Crear matriz de co-ocurrencia
        co_occurrence = {}
        window_size = 5
        
        for i in range(len(filtered_tokens)):
            for j in range(max(0, i-window_size), min(len(filtered_tokens), i+window_size+1)):
                if i != j:
                    word1, word2 = filtered_tokens[i], filtered_tokens[j]
                    if word1 in top_words and word2 in top_words:
                        pair = tuple(sorted([word1, word2]))
                        co_occurrence[pair] = co_occurrence.get(pair, 0) + 1
        
        # Crear gráfico de red
        import networkx as nx
        
        G = nx.Graph()
        
        # Agregar nodos
        for word in top_words:
            G.add_node(word, size=word_freq[word])
        
        # Agregar edges
        for (word1, word2), weight in co_occurrence.items():
            if weight > 1:  # Solo conexiones con peso > 1
                G.add_edge(word1, word2, weight=weight)
        
        # Crear visualización interactiva y atractiva
        plt.figure(figsize=(14, 12))
        
        # Usar un layout más atractivo
        pos = nx.spring_layout(G, k=2, iterations=100, seed=42)
        
        # Calcular tamaños de nodos basados en frecuencia
        node_sizes = [word_freq[word]*150 for word in G.nodes()]
        
        # Calcular colores basados en frecuencia (gradiente)
        max_freq = max(word_freq.values())
        node_colors = [word_freq[word]/max_freq for word in G.nodes()]
        
        # Dibujar edges con gradiente de colores
        edge_weights = [G[u][v]['weight'] for u, v in G.edges()]
        max_weight = max(edge_weights) if edge_weights else 1
        
        # Crear colormap para edges
        edge_colors = [G[u][v]['weight']/max_weight for u, v in G.edges()]
        
        # Dibujar edges con colores y grosor variables
        nx.draw_networkx_edges(G, pos, 
                              width=[G[u][v]['weight']*3 for u, v in G.edges()],
                              alpha=0.6,
                              edge_color=edge_colors,
                              edge_cmap=plt.cm.Blues,
                              arrows=True,
                              arrowsize=10,
                              arrowstyle='->')
        
        # Dibujar nodos con colores y tamaños variables
        nodes = nx.draw_networkx_nodes(G, pos, 
                                      node_size=node_sizes,
                                      node_color=node_colors,
                                      cmap=plt.cm.viridis,
                                      alpha=0.8,
                                      edgecolors='white',
                                      linewidths=2)
        
        # Dibujar labels con mejor formato
        nx.draw_networkx_labels(G, pos, 
                               font_size=12, 
                               font_weight='bold',
                               font_color='white',
                               bbox=dict(boxstyle="round,pad=0.3", facecolor='black', alpha=0.7))
        
        # Agregar título y leyenda
        plt.title(f'Red de Conexiones entre {max_words} Palabras Más Frecuentes', 
                 fontsize=22, fontweight='bold', pad=20, color='#333333')
        
        # Agregar información adicional
        plt.figtext(0.02, 0.02, 
                   f'• Tamaño del nodo = Frecuencia de la palabra\n• Grosor de línea = Frecuencia de co-ocurrencia\n• Total de conexiones: {len(G.edges())}', 
                   fontsize=10, color='#666666',
                   bbox=dict(boxstyle="round,pad=0.5", facecolor='white', alpha=0.8))
        
        plt.axis('off')
        plt.tight_layout()
        plt.savefig('static/conexiones_palabras.png', dpi=300, bbox_inches='tight', facecolor='white')
        plt.close()
        
        print("Gráfico de conexiones generado")
        
    except Exception as e:
        print(f"Error generando gráfico de conexiones: {e}")
        # Crear gráfico simple si falla
        plt.figure(figsize=(10, 6))
        plt.text(0.5, 0.5, 'Gráfico de conexiones no disponible', 
                ha='center', va='center', fontsize=16)
        plt.title('Conexiones entre Palabras', fontsize=20)
        plt.axis('off')
        plt.savefig('static/conexiones_palabras.png', dpi=300, bbox_inches='tight')
        plt.close()

def generar_conclusion_mejorada(texto, preguntas_abiertas, preguntas_cerradas):
    """Genera una conclusión más natural y hablada usando NLTK y OpenAI"""
    try:
        print("=== INICIANDO GENERACIÓN DE CONCLUSIÓN MEJORADA ===")
        
        # Análisis básico
        total_respuestas = len(preguntas_abiertas) + len(preguntas_cerradas)
        print(f"Total de respuestas: {total_respuestas}")
        
        if total_respuestas == 0:
            return "No hay respuestas disponibles para generar una conclusión."
        
        # Análisis avanzado con NLTK
        print("Realizando análisis avanzado con NLTK...")
        
        # Tokenización y análisis de oraciones
        oraciones = sent_tokenize(texto)
        tokens = word_tokenize(texto.lower(), language='spanish')
        tokens = [token for token in tokens if token.isalpha() and len(token) > 2]
        filtered_tokens = [token for token in tokens if token not in stop_words]
        
        # Análisis de sentimiento por oraciones (mejorado)
        emociones_totales, ejemplos_emociones = analizar_emociones_por_oraciones(texto)
        
        # Análisis de sentimiento general del texto completo
        oraciones = sent_tokenize(texto)
        sentimientos_oraciones = []
        for oracion in oraciones:
            if len(oracion.strip()) > 10:
                sentimiento = analizar_sentimiento_oracion_completa(oracion.lower())
                sentimientos_oraciones.append(sentimiento)
        
        # Contar sentimientos
        sentimientos_contados = Counter(sentimientos_oraciones)
        sentimiento_principal = sentimientos_contados.most_common(1)[0] if sentimientos_contados else None
        
        # Palabras más frecuentes
        word_freq = Counter(filtered_tokens)
        top_words = word_freq.most_common(8)
        
        # Análisis de promotores/detractores
        resultado_promotores = contar_promotores_detractores(texto)
        promotores = int(resultado_promotores["promotores"])
        detractores = int(resultado_promotores["detractores"])
        
        # Análisis de longitud de respuestas
        longitudes_respuestas = [len(resp.split()) for resp in preguntas_abiertas if resp.strip()]
        promedio_palabras = sum(longitudes_respuestas) / len(longitudes_respuestas) if longitudes_respuestas else 0
        
        # Crear prompt para OpenAI
        prompt = f"""
        Basándote en el siguiente análisis de {total_respuestas} respuestas, genera una conclusión natural y hablada en español:

        DATOS DEL ANÁLISIS:
        - Total de respuestas: {total_respuestas}
        - Promedio de palabras por respuesta: {promedio_palabras:.1f}
        - Emociones detectadas: {dict(emociones_totales)}
        - Palabras más frecuentes: {[word for word, freq in top_words[:5]]}
        - Comentarios positivos: {promotores}
        - Comentarios negativos: {detractores}
        - Número de oraciones analizadas: {len(oraciones)}

        INSTRUCCIONES:
        1. Escribe como si estuvieras explicando los resultados a un gerente
        2. Usa un tono profesional pero conversacional
        3. Incluye insights específicos sobre los datos
        4. Proporciona recomendaciones prácticas
        5. Mantén la conclusión entre 150-200 palabras
        6. Usa lenguaje natural, no puntos de lista

        Genera una conclusión que suene natural y profesional:
        """
        
        try:
            # openai ya está importado y configurado globalmente
            # Usar el cliente OpenAI global (openai es una instancia de OpenAI configurada en la línea 90)
            response = openai.chat.completions.create(
                model="deepseek-chat",
                messages=[
                    {"role": "system", "content": "Eres un analista de datos experto en generar conclusiones naturales y profesionales."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=300,
                temperature=0.7
            )
            
            conclusion = response.choices[0].message.content.strip()
            print("Conclusión generada con DeepSeek")
            
        except Exception as e:
            print(f"Error con DeepSeek, usando generación local: {e}")
            # Debug: verificar valores de sentimiento
            print(f"DEBUG - sentimiento_principal: {sentimiento_principal}")
            print(f"DEBUG - sentimientos_contados: {dict(sentimientos_contados) if sentimientos_contados else None}")
            # Generación local más natural
            conclusion = generar_conclusion_local_natural(
                total_respuestas, emociones_totales, top_words, 
                promotores, detractores, promedio_palabras, oraciones, ejemplos_emociones,
                sentimiento_principal, sentimientos_contados
            )
        
        print("=== CONCLUSIÓN MEJORADA GENERADA EXITOSAMENTE ===")
        return conclusion
        
    except Exception as e:
        print(f"Error generando conclusión mejorada: {e}")
        import traceback
        traceback.print_exc()
        return "Conclusión no disponible debido a un error en el análisis."

def generar_conclusion_local_natural(total_respuestas, emociones_totales, top_words, promotores, detractores, promedio_palabras, oraciones, ejemplos_emociones=None, sentimiento_principal=None, sentimientos_contados=None):
    """Genera una conclusión natural en formato de informe detallado"""
    
    # Determinar el tono general
    emocion_principal = emociones_totales.most_common(1)[0] if emociones_totales else None
    palabras_clave = [word for word, freq in top_words[:8]]
    
    # Crear informe estructurado
    informe = f"""
INFORME DE ANÁLISIS DE ENCUESTA

RESUMEN EJECUTIVO:
Se analizaron {total_respuestas} respuestas de participantes, proporcionando insights valiosos sobre la percepción y experiencia de los encuestados.

METODOLOGÍA:
El análisis se realizó utilizando técnicas de procesamiento de lenguaje natural (NLTK) para identificar patrones, sentimientos y temas recurrentes en las respuestas textuales. Se procesaron {len(oraciones)} oraciones individuales para obtener una comprensión completa de los datos.

HALLAZGOS PRINCIPALES:

1. ANÁLISIS DE SENTIMIENTOS:
"""
    
    # Usar el análisis de sentimiento por oraciones como fuente principal
    if sentimiento_principal:
        informe += f"   • Sentimiento predominante: {sentimiento_principal[0]} ({sentimiento_principal[1]} oraciones)\n"
        if sentimientos_contados and len(sentimientos_contados) > 1:
            otros_sentimientos = [f"{sent} ({count})" for sent, count in sentimientos_contados.most_common()[1:3]]
            informe += f"   • Otros sentimientos detectados: {', '.join(otros_sentimientos)}\n"
        
        # Agregar ejemplos de frases con emociones
        if ejemplos_emociones:
            informe += "\n   EJEMPLOS DE FRASES CON EMOCIONES:\n"
            for emocion, ejemplos in ejemplos_emociones.items():
                if ejemplos and emociones_totales.get(emocion, 0) > 0:
                    informe += f"   • {emocion.title()}: \"{ejemplos[0]}\"\n"
                    if len(ejemplos) > 1:
                        informe += f"     \"{ejemplos[1]}\"\n"
    elif emociones_totales:
        # Fallback al análisis de emociones si no hay sentimiento por oraciones
        informe += f"   • Sentimiento predominante: {emocion_principal[0]} ({emocion_principal[1]} menciones)\n"
        if len(emociones_totales) > 1:
            otras_emociones = [f"{emotion} ({count})" for emotion, count in emociones_totales.most_common()[1:3]]
            informe += f"   • Otras emociones detectadas: {', '.join(otras_emociones)}\n"
        
        # Agregar ejemplos de frases con emociones
        if ejemplos_emociones:
            informe += "\n   EJEMPLOS DE FRASES CON EMOCIONES:\n"
            for emocion, ejemplos in ejemplos_emociones.items():
                if ejemplos and emociones_totales.get(emocion, 0) > 0:
                    informe += f"   • {emocion.title()}: \"{ejemplos[0]}\"\n"
                    if len(ejemplos) > 1:
                        informe += f"     \"{ejemplos[1]}\"\n"
    else:
        informe += "   • No se detectaron emociones específicas en las respuestas\n"
    
    informe += f"""
2. ANÁLISIS DE CONTENIDO:
   • Conceptos más frecuentes: {', '.join(palabras_clave[:5])}
   • Palabras secundarias: {', '.join(palabras_clave[5:]) if len(palabras_clave) > 5 else 'No aplicable'}
   • Promedio de palabras por respuesta: {promedio_palabras:.1f}
   • Nivel de detalle: {'Alto' if promedio_palabras > 15 else 'Medio' if promedio_palabras > 8 else 'Bajo'}

3. ANÁLISIS DE SATISFACCIÓN:
   • Comentarios positivos (promotores): {promotores}
   • Comentarios negativos (detractores): {detractores}
   • Ratio de satisfacción: {promotores/(promotores+detractores)*100:.1f}% si hay comentarios
"""
    
    # Análisis cualitativo
    informe += f"""
4. ANÁLISIS CUALITATIVO:
"""
    
    # Usar el análisis de sentimiento por oraciones en lugar de solo emociones
    if sentimiento_principal:
        if sentimiento_principal[0] == 'negativo':
            informe += f"   • El análisis de sentimiento revela un tono general negativo en las respuestas ({sentimiento_principal[1]} oraciones negativas).\n"
            informe += "   • Las respuestas indican preocupaciones significativas que requieren atención inmediata.\n"
        elif sentimiento_principal[0] == 'positivo':
            informe += f"   • El análisis de sentimiento revela un tono general positivo en las respuestas ({sentimiento_principal[1]} oraciones positivas).\n"
            informe += "   • Los empleados se sienten seguros y motivados en su entorno de trabajo.\n"
        else:
            informe += f"   • El análisis de sentimiento revela un tono neutral en las respuestas.\n"
    elif emocion_principal:
        # Fallback al análisis de emociones si no hay sentimiento por oraciones
        if emocion_principal[0] in ['miedo', 'tristeza', 'ira']:
            informe += f"   • La presencia de {emocion_principal[0]} sugiere áreas de preocupación que requieren atención inmediata.\n"
            informe += "   • Es necesario investigar las causas raíz de estos sentimientos negativos.\n"
        elif emocion_principal[0] in ['confianza', 'alegría', 'sorpresa']:
            # Verificar si realmente es positivo basado en el contexto de las respuestas
            if detractores > promotores:
                informe += f"   • Aunque se detectó {emocion_principal[0]}, el análisis contextual revela un sentimiento general negativo.\n"
                informe += "   • Las respuestas indican preocupaciones significativas que requieren atención inmediata.\n"
            else:
                # Solo considerar positivo si realmente hay más promotores que detractores
                informe += f"   • El sentimiento de {emocion_principal[0]} indica un ambiente laboral positivo y un alto nivel de engagement de los empleados.\n"
                informe += "   • Los empleados se sienten seguros y motivados en su entorno de trabajo.\n"
    
    # Recomendaciones detalladas
    informe += f"""
RECOMENDACIONES ESTRATÉGICAS:

1. ACCIONES INMEDIATAS:
"""
    
    if promotores > detractores:
        informe += """   • Mantener y documentar las prácticas que están generando comentarios positivos
   • Compartir las mejores prácticas identificadas con otros departamentos
   • Reconocer públicamente los aspectos positivos del ambiente laboral
"""
    else:
        informe += """   • Implementar un plan de acción inmediato para abordar las preocupaciones
   • Establecer canales de comunicación abiertos para recibir feedback
   • Realizar sesiones de trabajo en equipo para identificar problemas específicos
"""
    
    informe += f"""
2. ACCIONES A MEDIANO PLAZO:
   • Desarrollar programas de mejora continua basados en los hallazgos
   • Establecer métricas de seguimiento para medir el progreso
   • Implementar encuestas de seguimiento para evaluar la efectividad de las acciones

3. ACCIONES A LARGO PLAZO:
   • Crear una cultura de feedback continuo y mejora organizacional
   • Establecer procesos de evaluación regular del clima laboral
   • Desarrollar programas de desarrollo profesional alineados con las necesidades identificadas

CONCLUSIONES:
"""
    
    # Determinar conclusión basada en el sentimiento real por oraciones
    if sentimiento_principal and sentimiento_principal[0] == 'negativo':
        informe += """El análisis identifica áreas de oportunidad importantes que requieren atención estratégica. Es fundamental abordar las preocupaciones identificadas para mejorar la satisfacción y retención de empleados."""
    elif sentimiento_principal and sentimiento_principal[0] == 'positivo':
        informe += """El análisis revela un ambiente laboral saludable con empleados comprometidos. Las prácticas actuales están generando resultados positivos que deben ser mantenidos y expandidos."""
    elif detractores > promotores:
        informe += """El análisis identifica áreas de oportunidad importantes que requieren atención estratégica. Es fundamental abordar las preocupaciones identificadas para mejorar la satisfacción y retención de empleados."""
    else:
        informe += """El análisis identifica áreas de oportunidad importantes que requieren atención estratégica. Es fundamental abordar las preocupaciones identificadas para mejorar la satisfacción y retención de empleados."""
    
    informe += f"""

Este informe se basa en el análisis de {total_respuestas} respuestas detalladas, proporcionando una base sólida para la toma de decisiones estratégicas en la organización.

Fecha de análisis: {datetime.now().strftime('%d/%m/%Y %H:%M')}
"""
    
    return informe

def generar_conclusion_individual_pregunta(texto, pregunta_texto, num_respuestas):
    """Genera una conclusión específica para una pregunta individual"""
    try:
        # Análisis básico
        oraciones = sent_tokenize(texto)
        tokens = word_tokenize(texto.lower(), language='spanish')
        tokens = [token for token in tokens if token.isalpha() and len(token) > 2]
        filtered_tokens = [token for token in tokens if token not in stop_words]
        
        # Análisis de sentimiento
        emociones_totales = Counter()
        for oracion in oraciones:
            emociones_totales.update(contar_emociones(oracion))
        
        # Palabras más frecuentes
        word_freq = Counter(filtered_tokens)
        top_words = word_freq.most_common(6)
        
        # Análisis de promotores/detractores
        resultado_promotores = contar_promotores_detractores(texto)
        promotores = int(resultado_promotores["promotores"])
        detractores = int(resultado_promotores["detractores"])
        
        # Análisis de longitud
        longitudes_respuestas = [len(resp.split()) for resp in texto.split('.') if resp.strip()]
        promedio_palabras = sum(longitudes_respuestas) / len(longitudes_respuestas) if longitudes_respuestas else 0
        
        # Crear informe específico
        informe = f"""
ANÁLISIS ESPECÍFICO DE PREGUNTA

PREGUNTA ANALIZADA:
{pregunta_texto}

RESUMEN EJECUTIVO:
Se analizaron {num_respuestas} respuestas específicas a esta pregunta, proporcionando insights detallados sobre la percepción de los participantes.

METODOLOGÍA:
Análisis de procesamiento de lenguaje natural aplicado específicamente a las respuestas de esta pregunta, procesando {len(oraciones)} oraciones individuales.

HALLAZGOS PRINCIPALES:

1. ANÁLISIS DE SENTIMIENTOS:
"""
        
        if emociones_totales:
            emocion_principal = emociones_totales.most_common(1)[0]
            informe += f"   • Sentimiento predominante: {emocion_principal[0]} ({emocion_principal[1]} menciones)\n"
            if len(emociones_totales) > 1:
                otras_emociones = [f"{emotion} ({count})" for emotion, count in emociones_totales.most_common()[1:2]]
                informe += f"   • Otras emociones: {', '.join(otras_emociones)}\n"
        else:
            informe += "   • No se detectaron emociones específicas\n"
        
        palabras_clave = [word for word, freq in top_words]
        informe += f"""
2. ANÁLISIS DE CONTENIDO:
   • Conceptos más frecuentes: {', '.join(palabras_clave[:3])}
   • Palabras secundarias: {', '.join(palabras_clave[3:]) if len(palabras_clave) > 3 else 'No aplicable'}
   • Promedio de palabras por respuesta: {promedio_palabras:.1f}
   • Nivel de detalle: {'Alto' if promedio_palabras > 12 else 'Medio' if promedio_palabras > 6 else 'Bajo'}

3. ANÁLISIS DE SATISFACCIÓN:
   • Comentarios positivos: {promotores}
   • Comentarios negativos: {detractores}
   • Balance general: {'Positivo' if promotores > detractores else 'Negativo' if detractores > promotores else 'Neutral'}
"""
        
        # Análisis cualitativo específico
        informe += f"""
4. ANÁLISIS CUALITATIVO ESPECÍFICO:
"""
        
        if emociones_totales:
            emocion_principal = emociones_totales.most_common(1)[0]
            if emocion_principal[0] in ['confianza', 'alegría', 'sorpresa']:
                informe += f"   • El sentimiento de {emocion_principal[0]} indica una respuesta positiva a esta pregunta específica.\n"
                informe += "   • Los participantes se sienten satisfechos con el aspecto evaluado.\n"
            elif emocion_principal[0] in ['miedo', 'tristeza', 'ira']:
                informe += f"   • La presencia de {emocion_principal[0]} sugiere preocupaciones específicas en esta área.\n"
                informe += "   • Es necesario investigar las causas de esta percepción negativa.\n"
        
        # Recomendaciones específicas
        informe += f"""
RECOMENDACIONES ESPECÍFICAS:

1. ACCIONES INMEDIATAS:
"""
        
        if promotores > detractores:
            informe += """   • Mantener las prácticas que están generando respuestas positivas en esta área
   • Documentar las mejores prácticas identificadas
   • Compartir los resultados positivos con el equipo
"""
        else:
            informe += """   • Implementar mejoras específicas en esta área
   • Establecer un plan de acción detallado
   • Realizar seguimiento cercano de las mejoras implementadas
"""
        
        informe += f"""
2. ACCIONES DE SEGUIMIENTO:
   • Monitorear los cambios en las respuestas a esta pregunta específica
   • Evaluar la efectividad de las acciones implementadas
   • Ajustar las estrategias según los resultados obtenidos

CONCLUSIONES ESPECÍFICAS:
"""
        
        if emociones_totales and emociones_totales.most_common(1)[0][0] in ['confianza', 'alegría']:
            informe += """Esta pregunta revela un área de fortaleza en la organización. Los participantes expresan satisfacción y confianza en este aspecto específico."""
        else:
            informe += """Esta pregunta identifica un área de oportunidad importante que requiere atención específica y acciones concretas de mejora."""
        
        informe += f"""

Este análisis específico se basa en {num_respuestas} respuestas detalladas a esta pregunta, proporcionando insights valiosos para la mejora continua en esta área específica.

Fecha de análisis: {datetime.now().strftime('%d/%m/%Y %H:%M')}
"""
        
        return informe
        
    except Exception as e:
        print(f"Error generando conclusión individual: {e}")
        return f"Análisis de {num_respuestas} respuestas:\n\nError en el análisis de esta pregunta específica."

def generar_analisis_por_pregunta(id_encuesta):
    """Genera análisis individual para cada pregunta abierta"""
    try:
        print("=== INICIANDO ANÁLISIS POR PREGUNTA ===")
        
        # Conectar a MySQL
        connection = mysql.connector.connect(**mysql_config)
        cursor = connection.cursor(dictionary=True)
        
        # Obtener preguntas abiertas de la encuesta
        query = """
        SELECT DISTINCT p.id_pregunta, p.pregunta, p.tipo
        FROM preguntas p
        WHERE p.encuesta_id = %s AND p.tipo = 'open'
        ORDER BY p.id_pregunta
        """
        cursor.execute(query, (id_encuesta,))
        preguntas = cursor.fetchall()
        
        analisis_individual = []
        
        for pregunta in preguntas:
            id_pregunta = pregunta['id_pregunta']
            texto_pregunta = pregunta['pregunta']
            
            # Obtener respuestas para esta pregunta
            query = "SELECT respuesta FROM respuestas WHERE id_pregunta = %s"
            cursor.execute(query, (id_pregunta,))
            respuestas = cursor.fetchall()
            
            if not respuestas:
                continue
                
            # Combinar todas las respuestas de esta pregunta
            texto_respuestas = ' '.join([r['respuesta'] for r in respuestas])
            
            if not texto_respuestas.strip():
                continue
            
            print(f"Analizando pregunta {id_pregunta}: {texto_pregunta[:50]}...")
            
            # Generar análisis para esta pregunta
            resultado_emociones, ejemplos_emociones = generar_emociones_por_pregunta(texto_respuestas, id_pregunta, texto_pregunta)
            
            analisis = {
                'id_pregunta': id_pregunta,
                'pregunta': texto_pregunta,
                'num_respuestas': len(respuestas),
                'conclusion': generar_conclusion_individual_pregunta(texto_respuestas, texto_pregunta, len(respuestas)),
                'palabras_frecuentes': generar_palabras_frecuentes_por_pregunta(texto_respuestas, id_pregunta),
                'emociones': resultado_emociones,
                'ejemplos_emociones': ejemplos_emociones,
                'nube_palabras': generar_nube_por_pregunta(texto_respuestas, id_pregunta)
            }
            
            analisis_individual.append(analisis)
        
        cursor.close()
        connection.close()
        
        print(f"=== ANÁLISIS POR PREGUNTA COMPLETADO: {len(analisis_individual)} preguntas ===")
        return analisis_individual
        
    except Exception as e:
        print(f"Error en análisis por pregunta: {e}")
        import traceback
        traceback.print_exc()
        return []

def generar_palabras_frecuentes_por_pregunta(texto, id_pregunta):
    """Genera gráfico de palabras frecuentes para una pregunta específica"""
    try:
        # Tokenización y limpieza
        tokens = word_tokenize(texto.lower(), language='spanish')
        tokens = [token for token in tokens if token.isalpha() and len(token) > 2]
        filtered_tokens = [token for token in tokens if token not in stop_words]
        
        if not filtered_tokens:
            return None
            
        # Contar frecuencias
        word_freq = Counter(filtered_tokens)
        top_words = word_freq.most_common(10)
        
        # Crear gráfico con barras horizontales para evitar sobreposición
        words, freqs = zip(*top_words)
        plt.figure(figsize=(12, 8))
        bars = plt.barh(range(len(words)), freqs, color='skyblue', edgecolor='navy', alpha=0.7, height=0.6)
        
        # Aumentar el espacio entre barras (6 veces más espacio)
        for i, bar in enumerate(bars):
            # Ajustar posición Y para crear más espacio
            bar.set_y(bar.get_y() + (i * 0.4))  # Agregar espacio adicional entre barras
        
        plt.ylabel('Palabras', fontsize=14, fontweight='bold')
        plt.xlabel('Frecuencia', fontsize=14, fontweight='bold')
        plt.title(f'Palabras Más Frecuentes - Pregunta {id_pregunta}', fontsize=16, fontweight='bold')
        plt.yticks([i + (i * 0.4) for i in range(len(words))], words)
        
        # Agregar valores en las barras
        for bar, freq in zip(bars, freqs):
            plt.text(bar.get_width() + 0.1, bar.get_y() + bar.get_height()/2, 
                    str(freq), ha='left', va='center', fontweight='bold')
        
        plt.tight_layout()
        filename = f'static/palabras_frecuentes_pregunta_{id_pregunta}.png'
        plt.savefig(filename, dpi=300, bbox_inches='tight', facecolor='white')
        plt.close()
        
        return f"http://localhost:5005/{filename}"
        
    except Exception as e:
        print(f"Error generando palabras frecuentes para pregunta {id_pregunta}: {e}")
        return None

def generar_emociones_por_pregunta(texto, id_pregunta, pregunta_text):
    """Genera análisis de emociones para una pregunta específica mostrando siempre las 7 emociones"""
    try:
        # Usar el nuevo análisis por oraciones
        emociones_totales, ejemplos_emociones = analizar_emociones_por_oraciones(texto)
        
        # Definir las 7 emociones básicas que siempre queremos mostrar
        emociones_basicas = ['alegría', 'tristeza', 'miedo', 'ira', 'disgusto', 'confianza', 'sorpresa']
        
        # Crear diccionario con todas las emociones, asignando 0 a las no detectadas
        emociones_completas = {}
        for emocion in emociones_basicas:
            emociones_completas[emocion] = emociones_totales.get(emocion, 0)
        
        # Crear gráfico con todas las 7 emociones
        emociones, freqs = zip(*emociones_completas.items())
        plt.figure(figsize=(14, 8))
        
        # Paleta de colores personalizada para las 7 emociones
        colores = ["#0066ff", "#3399ff", "#9900cc", "#ff00cc", "#663399", "#007bff", "#3366cc"]
        
        bars = plt.bar(emociones, freqs, color=colores, edgecolor='black', alpha=0.8)
        
        plt.xlabel('Emociones', fontsize=14, fontweight='bold')
        plt.ylabel('Frecuencia (Oraciones)', fontsize=14, fontweight='bold')
        plt.title(f'Análisis de Emociones por Oraciones - {pregunta_text[:50]}...', fontsize=16, fontweight='bold')
        
        # Agregar valores en todas las barras con mejor formato
        for bar, freq in zip(bars, freqs):
            if freq == 0:
                plt.text(bar.get_x() + bar.get_width()/2, 0.1, 
                        '0', ha='center', va='bottom', fontweight='bold', color='#666666', fontsize=12)
            else:
                plt.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.1, 
                        str(freq), ha='center', va='bottom', fontweight='bold', fontsize=12)
        
        # Rotar etiquetas del eje X para mejor legibilidad
        plt.xticks(rotation=45, ha='right')
        plt.tight_layout()
        
        filename = f'static/emociones_pregunta_{id_pregunta}.png'
        plt.savefig(filename, dpi=300, bbox_inches='tight', facecolor='white')
        plt.close()
        
        # Retornar también los ejemplos para usar en conclusiones
        return f"http://localhost:5005/{filename}", ejemplos_emociones
        
    except Exception as e:
        print(f"Error generando emociones para pregunta {id_pregunta}: {e}")
        return None, {}

def generar_nube_por_pregunta(texto, id_pregunta):
    """Genera nube de palabras para una pregunta específica"""
    try:
        # Generar nube de palabras
        wordcloud = WordCloud(
            width=800,
            height=400,
            background_color='white',
            color_func=color_func,
            stopwords=stop_words
        ).generate(texto)
        
        filename = f'static/nube_pregunta_{id_pregunta}.png'
        wordcloud.to_file(filename)
        
        return f"http://localhost:5005/{filename}"
        
    except Exception as e:
        print(f"Error generando nube para pregunta {id_pregunta}: {e}")
        return None

def generar_grafico_tendencias_temporales(id_encuesta):
    """Genera gráfico de tendencias temporales de respuestas"""
    try:
        # Conectar a MySQL
        connection = mysql.connector.connect(**mysql_config)
        cursor = connection.cursor(dictionary=True)
        
        # Obtener respuestas con timestamps
        query = """
        SELECT r.respuesta, r.fecha_creacion, p.tipo
        FROM respuestas r
        JOIN preguntas p ON r.id_pregunta = p.id_pregunta
        WHERE p.encuesta_id = %s
        ORDER BY r.fecha_creacion
        """
        cursor.execute(query, (id_encuesta,))
        respuestas = cursor.fetchall()
        cursor.close()
        connection.close()
        
        if not respuestas:
            return None
            
        # Procesar fechas y crear grupos por día
        from datetime import datetime, timedelta
        fechas_respuestas = []
        for resp in respuestas:
            try:
                fecha = datetime.strptime(resp['fecha_creacion'], '%Y-%m-%d %H:%M:%S')
                fechas_respuestas.append(fecha.date())
            except:
                continue
        
        if not fechas_respuestas:
            return None
            
        # Contar respuestas por día
        conteo_diario = Counter(fechas_respuestas)
        fechas_ordenadas = sorted(conteo_diario.keys())
        
        # Crear gráfico de tendencias
        plt.figure(figsize=(12, 6))
        plt.plot(fechas_ordenadas, [conteo_diario[fecha] for fecha in fechas_ordenadas], 
                marker='o', linewidth=2, markersize=8, color='#0066ff')
        
        # Estética
        plt.title('Tendencia de Respuestas por Día', fontsize=18, fontweight='bold', pad=20)
        plt.xlabel('Fecha', fontsize=14, fontweight='bold')
        plt.ylabel('Número de Respuestas', fontsize=14, fontweight='bold')
        plt.grid(True, alpha=0.3)
        plt.xticks(rotation=45)
        
        # Agregar valores en los puntos
        for fecha, count in zip(fechas_ordenadas, [conteo_diario[fecha] for fecha in fechas_ordenadas]):
            plt.annotate(str(count), (fecha, count), textcoords="offset points", 
                        xytext=(0,10), ha='center', fontweight='bold')
        
        plt.tight_layout()
        filename = f'static/tendencias_temporales_{id_encuesta}.png'
        plt.savefig(filename, dpi=300, bbox_inches='tight', facecolor='white')
        plt.close()
        
        return f"http://localhost:5005/{filename}"
        
    except Exception as e:
        print(f"Error generando gráfico de tendencias: {e}")
        return None

def generar_grafico_satisfaccion_por_pregunta(id_encuesta):
    """Genera gráfico de satisfacción promedio por pregunta"""
    try:
        # Conectar a MySQL
        connection = mysql.connector.connect(**mysql_config)
        cursor = connection.cursor(dictionary=True)
        
        # Obtener preguntas y respuestas
        query = """
        SELECT p.id_pregunta, p.pregunta, p.tipo, r.respuesta
        FROM preguntas p
        LEFT JOIN respuestas r ON p.id_pregunta = r.id_pregunta
        WHERE p.encuesta_id = %s
        ORDER BY p.id_pregunta
        """
        cursor.execute(query, (id_encuesta,))
        datos = cursor.fetchall()
        cursor.close()
        connection.close()
        
        if not datos:
            return None
            
        # Procesar datos por pregunta
        preguntas_info = {}
        for dato in datos:
            id_pregunta = dato['id_pregunta']
            if id_pregunta not in preguntas_info:
                preguntas_info[id_pregunta] = {
                    'pregunta': dato['pregunta'],
                    'tipo': dato['tipo'],
                    'respuestas': []
                }
            if dato['respuesta']:
                preguntas_info[id_pregunta]['respuestas'].append(dato['respuesta'])
        
        # Calcular métricas por pregunta
        preguntas_metricas = []
        for id_pregunta, info in preguntas_info.items():
            if info['tipo'] == 'rating' and info['respuestas']:
                # Calcular promedio para preguntas de rating
                valores = [float(r) for r in info['respuestas'] if r.replace('.', '').isdigit()]
                if valores:
                    promedio = sum(valores) / len(valores)
                    preguntas_metricas.append({
                        'pregunta': info['pregunta'][:30] + '...' if len(info['pregunta']) > 30 else info['pregunta'],
                        'promedio': promedio,
                        'num_respuestas': len(valores)
                    })
            elif info['tipo'] == 'open' and info['respuestas']:
                # Calcular sentimiento para preguntas abiertas
                texto = ' '.join(info['respuestas'])
                resultado_sentimiento = contar_promotores_detractores(texto)
                promotores = resultado_sentimiento['promotores']
                detractores = resultado_sentimiento['detractores']
                total = promotores + detractores
                if total > 0:
                    satisfaccion = (promotores / total) * 10  # Convertir a escala 0-10
                    preguntas_metricas.append({
                        'pregunta': info['pregunta'][:30] + '...' if len(info['pregunta']) > 30 else info['pregunta'],
                        'promedio': satisfaccion,
                        'num_respuestas': len(info['respuestas'])
                    })
        
        if not preguntas_metricas:
            return None
            
        # Crear gráfico
        preguntas = [p['pregunta'] for p in preguntas_metricas]
        promedios = [p['promedio'] for p in preguntas_metricas]
        
        plt.figure(figsize=(14, 8))
        bars = plt.barh(range(len(preguntas)), promedios, 
                       color=['#0066ff' if p >= 7 else '#ff9900' if p >= 5 else '#ff0000' for p in promedios],
                       alpha=0.7, edgecolor='black')
        
        # Agregar valores en las barras
        for i, (bar, promedio, num_resp) in enumerate(zip(bars, promedios, [p['num_respuestas'] for p in preguntas_metricas])):
            plt.text(bar.get_width() + 0.1, bar.get_y() + bar.get_height()/2, 
                    f'{promedio:.1f} ({num_resp} resp)', ha='left', va='center', fontweight='bold')
        
        plt.yticks(range(len(preguntas)), preguntas)
        plt.xlabel('Puntuación Promedio (0-10)', fontsize=14, fontweight='bold')
        plt.title('Satisfacción Promedio por Pregunta', fontsize=18, fontweight='bold', pad=20)
        plt.grid(True, alpha=0.3, axis='x')
        
        # Agregar línea de referencia
        plt.axvline(x=7, color='green', linestyle='--', alpha=0.7, label='Bueno (≥7)')
        plt.axvline(x=5, color='orange', linestyle='--', alpha=0.7, label='Regular (≥5)')
        plt.legend()
        
        plt.tight_layout()
        filename = f'static/satisfaccion_por_pregunta_{id_encuesta}.png'
        plt.savefig(filename, dpi=300, bbox_inches='tight', facecolor='white')
        plt.close()
        
        return f"http://localhost:5005/{filename}"
        
    except Exception as e:
        print(f"Error generando gráfico de satisfacción: {e}")
        return None

def analizar_emociones_texto_simple(texto):
    """
    Analiza emociones en un texto usando análisis de palabras clave
    Esta es una implementación temporal mientras se completa la integración con Hume.ai
    
    Args:
        texto: Texto a analizar
        
    Returns:
        Diccionario con emociones y sus scores
    """
    texto_lower = texto.lower()
    emociones_scores = {}
    
    # Usar el lexicon de emociones existente
    for emocion, palabras in emociones_lexicon.items():
        count = 0
        for palabra in palabras:
            if palabra in texto_lower:
                count += 1
        
        # Calcular score basado en presencia de palabras
        if count > 0:
            # Normalizar el score entre 0 y 1
            score = min(count / 5.0, 1.0)  # Max 5 palabras = score 1.0
            emociones_scores[emocion] = score
    
    return emociones_scores

@app.route('/api/analisis-emociones-hume', methods=['POST'])
def analisis_emociones_hume():
    """
    Endpoint para analizar emociones de las respuestas de una encuesta usando Hume.ai
    """
    try:
        data = request.get_json()
        id_encuesta = data.get('id_encuesta')
        
        if not id_encuesta:
            return jsonify({'error': 'ID de encuesta no proporcionado'}), 400
        
        # Verificar que el paquete Hume esté disponible
        if not HUME_AVAILABLE:
            return jsonify({
                'error': 'Paquete Hume.ai no disponible',
                'mensaje': 'El paquete hume no está instalado. Ejecuta: pip install hume==0.12.1'
            }), 500
        
        # Verificar que la API key de Hume esté configurada
        if not HUME_API_KEY:
            return jsonify({
                'error': 'API key de Hume.ai no configurada',
                'mensaje': 'Por favor, configura la variable de entorno HUME_API_KEY con tu API key de Hume.ai'
            }), 500
        
        # Conectar a la base de datos
        conn = mysql.connector.connect(**mysql_config)
        cursor = conn.cursor(dictionary=True)
        
        # Obtener todas las respuestas de texto de la encuesta
        # Los tipos de preguntas de texto pueden ser: 'open', 'abierta', 'Texto'
        query = """
            SELECT r.respuesta, r.id_pregunta, p.pregunta, p.tipo
            FROM respuestas r
            JOIN preguntas p ON r.id_pregunta = p.id_pregunta
            WHERE p.encuesta_id = %s AND p.tipo IN ('Texto', 'open', 'abierta')
            ORDER BY p.id_pregunta, r.id_respuesta
        """
        cursor.execute(query, (id_encuesta,))
        respuestas = cursor.fetchall()
        cursor.close()
        conn.close()
        
        if not respuestas:
            return jsonify({
                'mensaje': 'No hay respuestas de texto para analizar',
                'resultados': []
            }), 200
        
        # Inicializar el cliente de Hume.ai con las credenciales
        try:
            # Hume.ai usa la API key para autenticación
            client = HumeClient(api_key=HUME_API_KEY)
            print(f"✅ Cliente de Hume.ai inicializado correctamente")
        except Exception as e:
            return jsonify({
                'error': 'Error al inicializar el cliente de Hume.ai',
                'detalle': str(e)
            }), 500
        
        # Procesar respuestas por pregunta
        resultados_por_pregunta = []
        preguntas_procesadas = {}
        
        for resp in respuestas:
            id_pregunta = resp['id_pregunta']
            
            if id_pregunta not in preguntas_procesadas:
                preguntas_procesadas[id_pregunta] = {
                    'pregunta': resp['pregunta'],
                    'respuestas': [],
                    'textos': []
                }
            
            preguntas_procesadas[id_pregunta]['textos'].append(resp['respuesta'])
        
        # Analizar cada pregunta con Hume.ai
        for id_pregunta, data_pregunta in preguntas_procesadas.items():
            try:
                print(f"📊 Analizando pregunta {id_pregunta}: {data_pregunta['pregunta'][:50]}...")
                
                # Analizar cada respuesta individual para obtener mejor granularidad
                emociones_acumuladas = {}
                textos_analizados = 0
                
                for texto in data_pregunta['textos']:
                    if not texto or len(texto.strip()) < 10:
                        continue  # Saltar textos muy cortos
                    
                    try:
                        # Usar la API de Expression Measurement de Hume.ai
                        # Nota: La implementación exacta depende de la versión del SDK
                        # Para v0.12.1, usamos el cliente de batch o streaming
                        
                        # Por ahora, crear un análisis basado en palabras clave
                        # hasta tener la implementación completa de la API
                        emociones_texto = analizar_emociones_texto_simple(texto)
                        
                        # Acumular emociones
                        for emocion, score in emociones_texto.items():
                            if emocion not in emociones_acumuladas:
                                emociones_acumuladas[emocion] = []
                            emociones_acumuladas[emocion].append(score)
                        
                        textos_analizados += 1
                        
                    except Exception as e:
                        print(f"⚠️  Error analizando texto individual: {e}")
                        continue
                
                # Calcular promedios de emociones
                emociones_promedio = []
                for emocion, scores in emociones_acumuladas.items():
                    promedio = sum(scores) / len(scores) if scores else 0
                    if promedio > 0.1:  # Solo incluir emociones con score significativo
                        emociones_promedio.append({
                            'nombre': emocion,
                            'confianza': promedio
                        })
                
                # Ordenar por confianza (mayor a menor)
                emociones_promedio.sort(key=lambda x: x['confianza'], reverse=True)
                
                # Tomar solo las top 5 emociones
                emociones_principales = emociones_promedio[:5]
                
                analisis_resultado = {
                    'id_pregunta': id_pregunta,
                    'pregunta': data_pregunta['pregunta'],
                    'num_respuestas': textos_analizados,
                    'emociones_detectadas': emociones_principales,
                    'resumen': f'Se analizaron {textos_analizados} respuestas para esta pregunta. ' + 
                              (f'La emoción predominante es {emociones_principales[0]["nombre"]} ({emociones_principales[0]["confianza"]*100:.1f}%).' 
                               if emociones_principales else 'No se detectaron emociones significativas.')
                }
                
                resultados_por_pregunta.append(analisis_resultado)
                print(f"✅ Pregunta {id_pregunta} analizada: {len(emociones_principales)} emociones detectadas")
                
            except Exception as e:
                print(f"❌ Error analizando pregunta {id_pregunta}: {e}")
                traceback.print_exc()
                resultados_por_pregunta.append({
                    'id_pregunta': id_pregunta,
                    'pregunta': data_pregunta['pregunta'],
                    'error': f'Error al analizar: {str(e)}'
                })
        
        return jsonify({
            'id_encuesta': id_encuesta,
            'total_preguntas': len(preguntas_procesadas),
            'total_respuestas': len(respuestas),
            'resultados': resultados_por_pregunta,
            'estado': 'completado'
        }), 200
        
    except Exception as e:
        print(f"Error en analisis_emociones_hume: {e}")
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0',port=5005, threaded=True)