"""
Manejo detallado de errores.
"""
import os
import sys
import traceback
from ..utils.response import get_package_version
from ..utils.logger import get_logger

logger = get_logger(__name__)

def handle_error(e: Exception, TEMA_DEBATE: str, inputs: dict):
    """
    Genera un reporte detallado de error.
    Usa logger en lugar de print para consistencia y soporte de archivos de log.
    """
    # ========== REPORTE DE ERROR DETALLADO ==========
    logger.error("\n" + "="*80)
    logger.error("🚨 ERROR DETECTADO - REPORTE DETALLADO")
    logger.error("="*80)
    
    # 1. Tipo de error y mensaje principal
    error_type = type(e).__name__
    error_message = str(e)
    logger.error(f"\n📋 TIPO DE ERROR: {error_type}")
    logger.error(f"💬 MENSAJE: {error_message}")
    
    # 2. Información de configuración actual
    logger.error("\n" + "-"*80)
    logger.error("⚙️  CONFIGURACIÓN ACTUAL:")
    logger.error("-"*80)
    # Lazy import para evitar dependencia circular
    try:
        from ..debate.config import get_llm
        llm = get_llm()
        model_name = llm.model_name if hasattr(llm, 'model_name') else getattr(llm, 'model', 'desconocido')
        temperature = llm.temperature
    except:
        model_name = "desconocido (no se pudo cargar config)"
        temperature = "desconocido"
    logger.error(f"  • Modelo configurado: {model_name}")
    logger.error(f"  • Temperature: {temperature}")
    api_key_present = bool(os.getenv("GOOGLE_API_KEY"))
    api_key_preview = ""
    if api_key_present:
        api_key_val = os.getenv("GOOGLE_API_KEY", "")
        if len(api_key_val) > 8:
            api_key_preview = f"{api_key_val[:5]}...{api_key_val[-4:]}"
        else:
            api_key_preview = "presente pero muy corta"
    logger.error(f"  • GOOGLE_API_KEY: {'✅ Presente (' + api_key_preview + ')' if api_key_present else '❌ NO ENCONTRADA'}")
    logger.error(f"  • Tema del debate: {TEMA_DEBATE}")
    logger.error(f"  • Turn count inicial: {inputs.get('turn_count', 0)}")
    
    # 3. Stack trace completo
    logger.error("\n" + "-"*80)
    logger.error("📚 STACK TRACE COMPLETO:")
    logger.error("-"*80)
    tb_lines = traceback.format_exception(type(e), e, e.__traceback__)
    stack_trace = ''.join(tb_lines)
    logger.error(stack_trace)
    
    # 4. Análisis específico del error
    logger.error("\n" + "-"*80)
    logger.error("🔍 ANÁLISIS DEL ERROR:")
    logger.error("-"*80)
    
    error_str = str(e).lower()
    
    # Errores relacionados con modelos
    if 'not found' in error_str or '404' in error_str or 'model' in error_str:
        logger.error("  ⚠️  ERROR RELACIONADO CON EL MODELO:")
        logger.error(f"     El modelo '{model_name}' no existe o no está disponible.")
        logger.error("     SOLUCIONES SUGERIDAS:")
        logger.error("     1. Ejecuta 'python check-models.py' para ver TODOS los modelos disponibles")
        logger.error("     2. Cambia el modelo en config.py a uno válido, por ejemplo:")
        
        # Intentar obtener modelos disponibles automáticamente
        available_models = []
        api_key = os.getenv("GOOGLE_API_KEY")
        if api_key:
            # Intentar con la librería nueva (google.genai)
            try:
                import google.genai as genai_new
                genai_new.configure(api_key=api_key)
                for m in genai_new.list_models():
                    if 'generateContent' in m.supported_generation_methods:
                        model_id = m.name.replace('models/', '')
                        available_models.append(model_id)
            except:
                # Intentar con la librería antigua (google.generativeai)
                try:
                    import google.generativeai as genai_old
                    genai_old.configure(api_key=api_key)
                    for m in genai_old.list_models():
                        if 'generateContent' in m.supported_generation_methods:
                            model_id = m.name.replace('models/', '')
                            available_models.append(model_id)
                except:
                    pass
        
        # Si no pudimos obtenerlos automáticamente, usar sugerencias basadas en modelos comunes actuales
        if not available_models:
            available_models = [
                "gemini-2.5-flash",
                "gemini-2.0-flash",
                "gemini-flash-latest",
                "gemini-2.5-pro",
                "gemini-pro-latest",
                "gemini-2.0-flash-lite"
            ]
        
        # Mostrar los primeros 6 modelos más relevantes (sin previews o experimentales)
        relevant_models = [m for m in available_models if 'preview' not in m.lower() and 'exp' not in m.lower()][:6]
        if not relevant_models:
            relevant_models = available_models[:6]
        
        for i, model in enumerate(relevant_models, 1):
            logger.error(f"        {i}. {model}")
        
        if len(available_models) > len(relevant_models):
            logger.error(f"        ... y {len(available_models) - len(relevant_models)} más (ejecuta check-models.py para ver todos)")
    
    # Errores de autenticación
    elif 'api key' in error_str or 'authentication' in error_str or '401' in error_str or '403' in error_str:
        logger.error("  ⚠️  ERROR DE AUTENTICACIÓN:")
        logger.error("     La API key no es válida o no tiene permisos.")
        logger.error("     SOLUCIONES SUGERIDAS:")
        logger.error("     1. Verifica que GOOGLE_API_KEY esté correctamente en el archivo .env")
        logger.error("     2. Obtén una nueva API key en: https://makersuite.google.com/app/apikey")
        logger.error("     3. Asegúrate de que la API key tenga permisos para Generative AI")
        logger.error("     4. Verifica que no haya espacios extra en el archivo .env")
    
    # Errores de rate limit
    elif 'rate limit' in error_str or '429' in error_str or 'quota' in error_str:
        logger.error("  ⚠️  ERROR DE LÍMITE DE USO:")
        logger.error("     Se ha excedido el límite de solicitudes o cuota.")
        logger.error("     SOLUCIONES SUGERIDAS:")
        logger.error("     1. Espera unos minutos antes de volver a intentar")
        logger.error("     2. Verifica tu cuota en Google Cloud Console")
        logger.error("     3. Considera usar un modelo diferente (flash es más rápido)")
    
    # Errores de red/conexión
    elif 'connection' in error_str or 'network' in error_str or 'timeout' in error_str:
        logger.error("  ⚠️  ERROR DE CONEXIÓN:")
        logger.error("     No se pudo conectar con los servidores de Google.")
        logger.error("     SOLUCIONES SUGERIDAS:")
        logger.error("     1. Verifica tu conexión a internet")
        logger.error("     2. Comprueba si hay firewall o proxy bloqueando la conexión")
        logger.error("     3. Intenta de nuevo en unos momentos")
    
    # Errores de validación de entrada
    elif 'validation' in error_str or 'invalid' in error_str or '400' in error_str:
        logger.error("  ⚠️  ERROR DE VALIDACIÓN:")
        logger.error("     Los datos enviados no son válidos.")
        logger.error("     SOLUCIONES SUGERIDAS:")
        logger.error("     1. Revisa el formato de los mensajes")
        logger.error("     2. Verifica que el tema del debate no esté vacío")
        logger.error("     3. Revisa los logs anteriores para ver qué datos se enviaron")
    
    # Error genérico
    else:
        logger.error("  ⚠️  ERROR GENÉRICO:")
        logger.error("     Se produjo un error inesperado.")
        logger.error("     SOLUCIONES SUGERIDAS:")
        logger.error("     1. Revisa el stack trace arriba para identificar la línea problemática")
        logger.error("     2. Verifica que todas las dependencias estén instaladas correctamente")
        logger.error("     3. Ejecuta: pip install --upgrade langchain-google-genai langgraph")
        logger.error("     4. Si el error persiste, reporta el error completo al equipo de desarrollo")
    
    # 5. Información del sistema (opcional pero útil)
    logger.error("\n" + "-"*80)
    logger.error("🖥️  INFORMACIÓN DEL SISTEMA:")
    logger.error("-"*80)
    logger.error(f"  • Python: {sys.version.split()[0]} ({sys.platform})")
    
    # Obtener versiones de las librerías principales
    langchain_version = get_package_version("langchain-google-genai", "langchain_google_genai")
    langgraph_version = get_package_version("langgraph", "langgraph")
    
    if langchain_version:
        logger.error(f"  • langchain-google-genai: {langchain_version}")
    else:
        logger.error("  • langchain-google-genai: ❌ NO INSTALADO")
    
    if langgraph_version:
        logger.error(f"  • langgraph: {langgraph_version}")
    else:
        logger.error("  • langgraph: ❌ NO INSTALADO")
    
    # 6. Ubicación del archivo de configuración
    env_path = os.path.join(os.getcwd(), '.env')
    logger.error(f"  • Ruta esperada de .env: {env_path}")
    logger.error(f"  • .env existe: {'✅ Sí' if os.path.exists(env_path) else '❌ No'}")
    
    logger.error("\n" + "="*80)
    logger.error("💡 TIP RÁPIDO: Ejecuta 'python check-models.py' para ver modelos disponibles")
    logger.error("="*80 + "\n")
