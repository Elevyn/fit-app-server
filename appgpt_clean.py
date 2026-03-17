from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import matplotlib

from analizarEmociones import AnalizadorEmociones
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
from datetime import datetime

from apscheduler.schedulers.background import BackgroundScheduler
import traceback
import seaborn as sns
from weasyprint import HTML
from pytz import timezone
import time


import speech_recognition as sr
from pydub import AudioSegment
from pydub.silence import split_on_silence

# Inicialización y configuración
app = Flask(__name__)
CORS(app)

# Configurar para servir archivos estáticos
app.static_folder = 'static'
app.static_url_path = '/static'

# Configurar para servir archivos estáticos
app.static_folder = 'static'
app.static_url_path = '/static'


analizador = AnalizadorEmociones(
        api_key=os.environ.get("DEEPSEEK_API_KEY", ""),
        base_url="https://api.deepseek.com",
        excel_path="respuestas_analisis.xlsx"
    )

conclusionIA = conclusionRespuestas(
        api_key=os.environ.get("DEEPSEEK_API_KEY", ""),
        base_url="https://api.deepseek.com",
        excel_path="respuestas_analisis.xlsx"
    )


# Colores para la nube de palabras
colors = ['#8A2BE2', '#1E90FF', '#9370DB', '#0000FF', '#483D8B']
conclusion_global = ""
 #openai.api_key desde variable de entorno OPENAI_API_KEY
# --- Nueva forma de inicializar el cliente OpenAI ---
# Opción 1: Si quieres usar la clave directamente en el código (NO RECOMENDADO para producción)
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

# Diccionario de emociones en español
emociones_lexicon = {
    'alegría': ['feliz', 'alegría', 'placer', 'gozo', 'disfrute', 'amor', 'sonrisa'],
    'tristeza': ['triste', 'infeliz', 'pena', 'dolor', 'depresión', 'llorar', 'lágrimas'],
    'miedo': ['miedo', 'asustado', 'aterrado', 'nervioso', 'ansiedad', 'pánico'],
    'ira': ['enojado', 'ira', 'furia', 'frustración', 'molestia', 'rabia'],
    'disgusto': ['disgusto', 'repulsión', 'asco', 'desagrado'],
    'confianza': ['confianza', 'seguridad', 'fe', 'esperanza'],
    'sorpresa': ['sorpresa', 'asombrado', 'impactado', 'sorprendido']
}


# Diccionarios de promotores y detractores
palabras_promotores = ["excelente", "bueno", "genial", "recomiendo", "satisfecho", "maravilloso"]
palabras_detractores = ["malo", "horrible", "insatisfecho", "no recomiendo", "decepcionante", "pesimo"]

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


def analizarEmociones(respuesta):
    analizador.cargar_historial()
    emocion = analizador.hacer_preguntas(respuesta['respuesta'])
    print("emociones:    " + ", ".join(emocion))
    return emocion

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
    words = word_tokenize(text.lower(), language='spanish')
    promotores = sum(1 for word in words if word in palabras_promotores)
    detractores = sum(1 for word in words if word in palabras_detractores)
    return {"promotores": promotores, "detractores": detractores}

# Función para asignar colores en la nube de palabras
def color_func(word, font_size, position, orientation, font_path, random_state):
    return random.choice(colors)

# Función para contar emociones en el texto
def contar_emociones(text):
    words = word_tokenize(text.lower(), language='spanish')
    emociones_contadas = Counter()
    for word in words:
        for emocion, palabras in emociones_lexicon.items():
            if word in palabras:
                emociones_contadas[emocion] += 1
    return emociones_contadas

def analizar_emociones_por_frases(texto):
    """
    Analiza emociones frase por frase para obtener mejor contexto
    Retorna: (emociones_totales, frases_con_emociones)
    """
    try:
        # Dividir en oraciones
        oraciones = sent_tokenize(texto)
        emociones_totales = Counter()
        frases_con_emociones = {
            'alegría': [],
            'tristeza': [],
            'miedo': [],
            'ira': [],
            'disgusto': [],
            'confianza': [],
            'sorpresa': []
        }
        
        # Diccionario expandido de emociones para mejor detección
        emociones_expandidas = {
            'alegría': [
                'feliz', 'alegría', 'alegre', 'contento', 'satisfecho', 'placer', 'gozo', 'disfrute', 
                'amor', 'sonrisa', 'júbilo', 'entusiasmo', 'optimismo', 'ilusión', 'esperanza', 
                'orgullo', 'gratitud', 'pasión', 'euforia', 'animado', 'encantado', 'radiante', 
                'dichoso', 'triunfo', 'bienestar', 'plenitud', 'exaltación', 'motivación', 'confiado',
                'paz interior', 'armonía', 'genial', 'fantástico', 'excelente', 'maravilloso',
                'increíble', 'perfecto', 'estupendo', 'magnífico', 'espléndido', 'formidable'
            ],
            'tristeza': [
                'triste', 'tristeza', 'infeliz', 'pena', 'dolor', 'depresión', 'llorar', 'lágrimas',
                'melancolía', 'nostalgia', 'desánimo', 'abatido', 'desconsolado', 'afligido',
                'desesperado', 'desalentado', 'pesimista', 'desmotivado', 'vacío', 'soledad',
                'angustia', 'sufrimiento', 'duelo', 'luto', 'desilusión', 'frustración emocional'
            ],
            'miedo': [
                'miedo', 'asustado', 'aterrado', 'nervioso', 'ansiedad', 'pánico', 'terror',
                'angustia', 'preocupación', 'inquietud', 'intranquilo', 'temor', 'sospecha',
                'desconfianza', 'incertidumbre', 'duda', 'aprensión', 'alarma', 'susto',
                'escalofrío', 'horror', 'pavor', 'fobia', 'fobias'
            ],
            'ira': [
                'enojado', 'ira', 'furia', 'frustración', 'molestia', 'rabia', 'indignación',
                'irritación', 'enojo', 'cólera', 'resentimiento', 'odio', 'hostilidad',
                'agresividad', 'violencia', 'bronca', 'cabreo', 'enfado', 'disgusto',
                'desagrado', 'repulsión', 'asco', 'desprecio', 'menosprecio'
            ],
            'disgusto': [
                'disgusto', 'repulsión', 'asco', 'desagrado', 'repugnancia', 'aversión',
                'rechazo', 'desaprobación', 'condena', 'critica', 'reproche', 'censura'
            ],
            'confianza': [
                'confianza', 'seguridad', 'fe', 'esperanza', 'tranquilidad', 'certeza',
                'optimismo', 'firmeza', 'determinación', 'decisión', 'valentía', 'fortaleza',
                'resiliencia', 'perseverancia', 'constancia', 'lealtad', 'honestidad',
                'transparencia', 'credibilidad', 'fiabilidad', 'competencia', 'capacidad'
            ],
            'sorpresa': [
                'sorpresa', 'asombrado', 'impactado', 'sorprendido', 'impresionado', 'deslumbrado',
                'maravillado', 'fascinado', 'intrigado', 'curiosidad', 'interés', 'atención',
                'conmoción', 'estupefacción', 'perplejidad', 'desconcertado', 'desorientado'
            ]
        }
        
        for oracion in oraciones:
            oracion_lower = oracion.lower()
            emociones_encontradas = []
            
            # Buscar emociones en la oración completa
            for emocion, palabras_clave in emociones_expandidas.items():
                for palabra in palabras_clave:
                    if palabra in oracion_lower:
                        emociones_encontradas.append(emocion)
                        # Guardar la frase con contexto
                        if len(frases_con_emociones[emocion]) < 3:  # Máximo 3 frases por emoción
                            frases_con_emociones[emocion].append(oracion.strip())
                        break  # Solo contar una vez por emoción por oración
            
            # Contar emociones encontradas en esta oración
            for emocion in emociones_encontradas:
                emociones_totales[emocion] += 1
        
        return emociones_totales, frases_con_emociones
        
    except Exception as e:
        print(f"Error en análisis de emociones por frases: {e}")
        return Counter(), {}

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

import re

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


@app.route('/generate-questions', methods=['POST'])
def generate_questions():
    """
    Genera preguntas de encuesta sugeridas basadas en un tema dado y tipos específicos.
    """
    data = request.json
    topic = data.get('topic', '').strip() # Ensure topic is stripped of whitespace
    existing_questions = data.get('existing_questions', [])
    num_questions = data.get('num_questions', 5)
    question_types = data.get('question_types', []) # Ej: ['abierta', 'cerrada', 'ranking']

    # Server-side validation for topic (frontend should also do this)
    if not topic:
        return jsonify({"error": "El tema es requerido para generar preguntas."}), 400

    # Removed client-side check for question_types based on new requirement
    # Frontend will handle the "must select a type" message.
    # If no types are selected, the frontend will effectively send an empty list,
    # and the backend will then default to generating a mix, as intended previously.

    try:
        system_content = (
            "Eres un asistente útil que genera preguntas de encuesta concisas, relevantes y variadas. "
            "Debes generar preguntas directamente sin explicaciones adicionales. "
            "Asegúrate de incluir los tipos de pregunta solicitados. "
            "Para las preguntas cerradas, incluye las opciones **separadas por comas** entre paréntesis (ej. ¿Pregunta? (Opción A, Opción B, Opción C)). "
            "Para las preguntas de ranking, indica un **rango numérico** claro (ej. Valora del 1 al 5, del 0 al 10). Evita preguntas de ranking que pidan ordenar listas de elementos no numéricos."
        )

        user_content = f"Genera {num_questions} preguntas de encuesta sobre el tema: '{topic}'. "

        if question_types:
            type_descriptions = []
            if 'abierta' in question_types:
                type_descriptions.append("preguntas abiertas")
            if 'cerrada' in question_types:
                type_descriptions.append("preguntas cerradas con 3-5 opciones a elegir, separadas por comas")
            if 'ranking' in question_types:
                type_descriptions.append("preguntas de ranking con un rango numérico claro (ej. del 1 al 5)")

            if type_descriptions:
                user_content += f"Prioriza los siguientes tipos de pregunta: {', '.join(type_descriptions)}. "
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
        
        if not texto_abierto.strip():
            return jsonify({"error": "No hay texto para analizar"}), 400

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
        valores_rating = []

        for pregunta in preguntas:
            cursor = connection.cursor(dictionary=True)
            query = "SELECT respuesta FROM respuestas WHERE id_pregunta = %s"
            cursor.execute(query, (pregunta["id_pregunta"],))
            respuestas = cursor.fetchall()
            cursor.close()

            valores_rating.extend([r["respuesta"].strip() for r in respuestas])

            # Contar ocurrencias asegurando que aparezcan todos los valores del 0 al 10
            todos_los_valores = {i: 0 for i in range(11)}
            conteo = Counter([int(r) for r in valores_rating if r.isdigit()])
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

        generar_nube_promotores(texto_abierto)
        generar_nube_detractores(texto_abierto)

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
    """Función para generar análisis de emociones - placeholder"""
    pass
def generar_emociones_por_pregunta(texto, id_pregunta, pregunta_text):
    """Genera análisis de emociones para una pregunta específica usando análisis por frases"""
    try:
        # Usar el nuevo análisis por frases
        emociones_totales, frases_con_emociones = analizar_emociones_por_frases(texto)
        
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
        colores = ["#FF6B6B", "#4ECDC4", "#45B7D1", "#96CEB4", "#FFEAA7", "#DDA0DD", "#98D8C8"]
        
        bars = plt.bar(emociones, freqs, color=colores, edgecolor='black', linewidth=1.5)
        
        plt.xlabel('Emociones Detectadas', fontsize=16, fontweight='bold')
        plt.ylabel('Frecuencia (Número de Frases)', fontsize=16, fontweight='bold')
        plt.title(f'Análisis de Emociones por Frases - {pregunta_text[:50]}...', fontsize=18, fontweight='bold', pad=20)
        
        # Rotar etiquetas del eje X para mejor legibilidad
        plt.xticks(rotation=45, ha='right')
        
        # Agregar valores en todas las barras con mejor formato
        for bar, freq in zip(bars, freqs):
            if freq == 0:
                plt.text(bar.get_x() + bar.get_width()/2, 0.1, 
                        '0', ha='center', va='bottom', fontweight='bold', 
                        color='#666666', fontsize=12)
            else:
                plt.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.1, 
                        str(freq), ha='center', va='bottom', fontweight='bold', 
                        color='#2C3E50', fontsize=14)
        
        # Agregar grid para mejor lectura
        plt.grid(axis='y', alpha=0.3, linestyle='--')
        
        # Ajustar layout
        plt.tight_layout()
        
        filename = f'static/emociones_pregunta_{id_pregunta}.png'
        plt.savefig(filename, dpi=300, bbox_inches='tight', facecolor='white')
        plt.close()
        
        # Retornar tanto la URL como las frases para usar en conclusiones
        return {
            'url_grafico': f"http://localhost:5005/{filename}",
            'emociones_totales': emociones_totales,
            'frases_con_emociones': frases_con_emociones,
            'total_frases_analizadas': len(sent_tokenize(texto))
        }
        
    except Exception as e:
        print(f"Error generando emociones para pregunta {id_pregunta}: {e}")
        return None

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

if __name__ == '__main__':
    app.run(host='0.0.0.0',port=5005, threaded=True)