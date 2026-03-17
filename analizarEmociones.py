import pickle
import time
import pandas as pd
from openai import OpenAI
import matplotlib.pyplot as plt
import seaborn as sns
from collections import Counter


class AnalizadorEmociones:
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
            "content": """
            Analiza las frases y dime qué sentimientos identificas entre estas en respuesta [miedo, sorpresa, asco, ira, desprecio, alegria, tristeza].
            Devuelve literalmente solo el listado de las emociones.
            La respuesta tiene que ser con este formato exacto (sin explicaciones): miedo, alegria, tristeza
            """
        }

    def cargar_historial(self):
        try:
            with open('conversationChat_cache.pkl', 'rb') as cache_file:
                self.conversation_history = pickle.load(cache_file)
                self.last_access_time = pickle.load(cache_file)
        except (FileNotFoundError, EOFError):
            self.conversation_history = [self.cargar_contenido()]
            self.last_access_time = time.time()

    def hacer_preguntas(self, respuestas):
        if time.time() - self.last_access_time > self.tiempo_limite:
            print("\n⏱ Historial superó el tiempo límite. Limpiando historial.")
            self.conversation_history = [self.conversation_history[0]]

        try:
            self.conversation_history.append({"role": "user", "content": respuestas})
            respuesta = ""
            chat = self.client.chat.completions.create(
                model="deepseek-chat",
                messages=self.conversation_history,
                stream=False
            )

            respuesta = chat.choices[0].message.content

            emociones = [e.strip() for e in respuesta.split(",") if e.strip()]
            self.conversation_history.pop()
            return emociones

        except Exception as e:
            print("\n⚠️ Error al obtener la respuesta:", e)