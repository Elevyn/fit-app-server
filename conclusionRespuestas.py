import pickle
import time
import pandas as pd
from openai import OpenAI
import matplotlib.pyplot as plt
import seaborn as sns
from collections import Counter


class conclusionRespuestas:
    def __init__(self, api_key, base_url, excel_path, tiempo_limite=60):
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.excel_path = excel_path
        self.tiempo_limite = tiempo_limite
        self.conversation_history = []
        self.last_access_time = time.time()
        self.emociones_totales = []
    def cargar_contenido(self):
        return {
            "role": "system",
            "content": """Analiza las preguntas de la encuesta y respuestas de empleados desde el punto de vista del bienestar emocional y clima organizacional. Si la respuesta es numérica (0,1,2,3,4,5,6,7,8,9,10) deberás suponer que la respuesta es un rango ascendente del 0 al 10.

                        Enfócate en los siguientes aspectos:

                        Emociones predominantes en las respuestas (positivas y negativas).

                        Conclusiones de la encuesta.

                        Sugerencia práctica para mejorar el bienestar emocional del equipo. (máximo 1 sugerencia. 
                        No sugieras nada respecto a feedback o encuestas).

                        Indica al final que este análisis fue generado por las tecnologías de la plataforma the-pulse. Responde en menos de 3000 caracteres. No uses emojis ni emoticones. (no menciones explicitamente el numero de empleados ni numero de pregunta o respuesta)"""
        }

    def cargar_historial(self):
        try:
            with open('conversationconclusion.pkl', 'rb') as cache_file:
                self.conversation_history = pickle.load(cache_file)
                self.last_access_time = pickle.load(cache_file)
        except (FileNotFoundError, EOFError):
            self.conversation_history = [self.cargar_contenido()]
            self.last_access_time = time.time()

    def hacer_preguntas(self, respuestas):

        try:
            self.conversation_history.append({"role": "user", "content": respuestas})
            respuesta = ""
            chat = self.client.chat.completions.create(
                model="deepseek-chat",
                messages=self.conversation_history,
                stream=False
            )

            respuesta = chat.choices[0].message.content

            self.conversation_history.pop()
            return respuesta

        except Exception as e:
            print("\n⚠️ Error al obtener la respuesta:", e)