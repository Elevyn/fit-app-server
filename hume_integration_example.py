"""
Ejemplo de integración completa con Hume.ai para análisis de emociones en texto

Este archivo muestra cómo implementar la integración real con la API de Hume.ai
para analizar emociones en las respuestas de texto de las encuestas.

Para usar este código:
1. Obtén tu API key de https://platform.hume.ai/
2. Configura la variable de entorno HUME_API_KEY
3. Reemplaza el código placeholder en appgpt.py con este código

Documentación de Hume.ai:
- https://dev.hume.ai/intro
- https://dev.hume.ai/docs/expression-measurement
- https://github.com/HumeAI/hume-python-sdk
"""

import os
from hume import HumeClient
from hume.expression_measurement.batch import Models
from hume.expression_measurement.batch.types import InferenceBaseRequest
from typing import List, Dict, Any
import asyncio

# Configuración
HUME_API_KEY = os.environ.get('HUME_API_KEY', '')


def analizar_texto_con_hume(textos: List[str], api_key: str) -> Dict[str, Any]:
    """
    Analiza una lista de textos usando Hume.ai Expression Measurement API
    
    Args:
        textos: Lista de textos a analizar
        api_key: API key de Hume.ai
        
    Returns:
        Diccionario con los resultados del análisis de emociones
    """
    
    if not api_key:
        raise ValueError("API key de Hume.ai no configurada")
    
    try:
        # Inicializar el cliente de Hume
        client = HumeClient(api_key=api_key)
        
        # Preparar los textos para el análisis
        # Hume.ai procesa texto a través de su API de Expression Measurement
        
        # Ejemplo de uso con la API de Batch (procesa múltiples textos)
        # Nota: Ajusta según la versión actual del SDK
        
        resultados = {
            'textos_analizados': len(textos),
            'emociones_por_texto': [],
            'resumen_emociones': {}
        }
        
        # OPCIÓN 1: Usando la API de Batch para múltiples textos
        # job = client.expression_measurement.batch.start_inference_job(
        #     text=textos,
        #     models=Models(language={})
        # )
        # 
        # # Esperar a que el job se complete
        # job.await_complete()
        # predictions = job.get_predictions()
        
        # OPCIÓN 2: Procesar cada texto individualmente (para respuestas en tiempo real)
        for i, texto in enumerate(textos):
            # Aquí iría la llamada real a la API de Hume.ai
            # El código exacto depende de la versión del SDK y el tipo de análisis
            
            # Ejemplo de estructura de respuesta esperada:
            analisis_texto = {
                'texto_id': i,
                'texto': texto[:100] + '...' if len(texto) > 100 else texto,
                'emociones': [
                    # Hume.ai devuelve emociones con scores/probabilidades
                    # Ejemplo de estructura:
                    # {
                    #     'nombre': 'joy',
                    #     'score': 0.85,
                    #     'confidence': 0.92
                    # }
                ],
                'sentimiento_principal': None,
                'intensidad': 0.0
            }
            
            resultados['emociones_por_texto'].append(analisis_texto)
        
        # Calcular resumen de emociones
        resultados['resumen_emociones'] = calcular_resumen_emociones(
            resultados['emociones_por_texto']
        )
        
        return resultados
        
    except Exception as e:
        raise Exception(f"Error al analizar con Hume.ai: {str(e)}")


def calcular_resumen_emociones(emociones_por_texto: List[Dict]) -> Dict[str, Any]:
    """
    Calcula un resumen de las emociones detectadas en todos los textos
    
    Args:
        emociones_por_texto: Lista de análisis de emociones por texto
        
    Returns:
        Resumen estadístico de las emociones
    """
    
    resumen = {
        'emociones_promedio': {},
        'emocion_dominante': None,
        'distribucion': {}
    }
    
    # Aquí iría la lógica para agregar las emociones
    # y calcular promedios, emociones dominantes, etc.
    
    return resumen


async def analizar_texto_async(textos: List[str], api_key: str) -> Dict[str, Any]:
    """
    Versión asíncrona del análisis de texto con Hume.ai
    Útil para integración con aplicaciones web que necesitan respuestas rápidas
    """
    
    from hume.client import AsyncHumeClient
    
    if not api_key:
        raise ValueError("API key de Hume.ai no configurada")
    
    try:
        async with AsyncHumeClient(api_key=api_key) as client:
            # Implementación asíncrona del análisis
            # Similar a la versión síncrona pero usando await
            
            resultados = {
                'textos_analizados': len(textos),
                'emociones_por_texto': [],
                'resumen_emociones': {}
            }
            
            # Procesar textos de forma asíncrona
            tasks = []
            for texto in textos:
                # Aquí irían las llamadas asíncronas a la API
                pass
            
            # Esperar a que todas las tareas se completen
            # results = await asyncio.gather(*tasks)
            
            return resultados
            
    except Exception as e:
        raise Exception(f"Error en análisis asíncrono: {str(e)}")


# Función de utilidad para integrar en Flask
def analizar_respuestas_encuesta(id_encuesta: int, respuestas: List[Dict]) -> Dict:
    """
    Función específica para analizar respuestas de encuesta
    
    Args:
        id_encuesta: ID de la encuesta
        respuestas: Lista de diccionarios con las respuestas
                   Cada diccionario debe tener: {
                       'id_pregunta': int,
                       'pregunta': str,
                       'respuesta': str
                   }
    
    Returns:
        Diccionario con resultados organizados por pregunta
    """
    
    api_key = os.environ.get('HUME_API_KEY', '')
    
    if not api_key:
        return {
            'error': 'API key no configurada',
            'mensaje': 'Configura la variable HUME_API_KEY'
        }
    
    resultados_por_pregunta = {}
    
    # Agrupar respuestas por pregunta
    preguntas = {}
    for resp in respuestas:
        id_pregunta = resp['id_pregunta']
        if id_pregunta not in preguntas:
            preguntas[id_pregunta] = {
                'pregunta': resp['pregunta'],
                'textos': []
            }
        preguntas[id_pregunta]['textos'].append(resp['respuesta'])
    
    # Analizar cada pregunta
    for id_pregunta, data in preguntas.items():
        try:
            analisis = analizar_texto_con_hume(
                textos=data['textos'],
                api_key=api_key
            )
            
            resultados_por_pregunta[id_pregunta] = {
                'pregunta': data['pregunta'],
                'num_respuestas': len(data['textos']),
                'analisis': analisis,
                'emociones_principales': extraer_emociones_principales(analisis),
                'resumen': generar_resumen_pregunta(analisis, data['pregunta'])
            }
            
        except Exception as e:
            resultados_por_pregunta[id_pregunta] = {
                'pregunta': data['pregunta'],
                'error': str(e)
            }
    
    return {
        'id_encuesta': id_encuesta,
        'total_preguntas': len(preguntas),
        'resultados': resultados_por_pregunta
    }


def extraer_emociones_principales(analisis: Dict, top_n: int = 5) -> List[Dict]:
    """
    Extrae las N emociones principales del análisis
    
    Args:
        analisis: Resultado del análisis de Hume.ai
        top_n: Número de emociones principales a extraer
        
    Returns:
        Lista de las emociones principales con sus scores
    """
    
    # Implementación para extraer y ordenar emociones
    emociones = []
    
    # Aquí iría la lógica para:
    # 1. Agregar todas las emociones de todos los textos
    # 2. Calcular promedios o sumas
    # 3. Ordenar por score/importancia
    # 4. Retornar las top N
    
    return emociones[:top_n]


def generar_resumen_pregunta(analisis: Dict, pregunta: str) -> str:
    """
    Genera un resumen textual del análisis de emociones para una pregunta
    
    Args:
        analisis: Resultado del análisis
        pregunta: Texto de la pregunta
        
    Returns:
        Resumen en texto natural
    """
    
    # Aquí iría la lógica para generar un resumen en lenguaje natural
    # basado en las emociones detectadas
    
    resumen = f"Se analizaron {analisis.get('textos_analizados', 0)} respuestas para la pregunta: {pregunta}"
    
    # Agregar información sobre emociones dominantes, patrones, etc.
    
    return resumen


# Ejemplo de uso
if __name__ == '__main__':
    # Este código solo se ejecuta si corres este archivo directamente
    # No se ejecuta cuando se importa como módulo
    
    print("🎭 Ejemplo de Integración con Hume.ai")
    print("=" * 60)
    
    # Verificar API key
    api_key = os.environ.get('HUME_API_KEY', '')
    if not api_key:
        print("⚠️  ADVERTENCIA: HUME_API_KEY no está configurada")
        print("Para usar este ejemplo:")
        print("  export HUME_API_KEY='tu-api-key-aqui'")
        print()
    else:
        print("✅ API key configurada")
        print()
        
        # Textos de ejemplo para analizar
        textos_ejemplo = [
            "Estoy muy feliz con el servicio, todo fue excelente",
            "Me siento frustrado con la lenta respuesta del soporte",
            "El producto es bueno pero podría mejorar en algunos aspectos"
        ]
        
        print(f"📝 Analizando {len(textos_ejemplo)} textos de ejemplo...")
        print()
        
        try:
            # Aquí harías la llamada real cuando tengas la API key
            # resultados = analizar_texto_con_hume(textos_ejemplo, api_key)
            # print("✅ Análisis completado!")
            # print(f"Resultados: {resultados}")
            
            print("ℹ️  Para ejecutar el análisis real, completa la implementación")
            print("   en la función analizar_texto_con_hume() con las llamadas")
            print("   reales a la API de Hume.ai según la documentación oficial.")
            
        except Exception as e:
            print(f"❌ Error: {e}")
    
    print()
    print("📚 Recursos:")
    print("  - Documentación: https://dev.hume.ai/intro")
    print("  - SDK Python: https://github.com/HumeAI/hume-python-sdk")
    print("  - API Reference: https://dev.hume.ai/reference")

