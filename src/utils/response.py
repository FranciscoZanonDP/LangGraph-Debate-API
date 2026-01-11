"""
Funciones auxiliares para procesar respuestas del LLM.
"""
from ..debate.constants import SKIP_KEYWORDS, DEBATE_MARKERS

def extract_response_content(response) -> str:
    """
    Extrae el contenido de la respuesta del LLM.
    Maneja tanto strings como listas (que pueden ocurrir en algunas versiones de la API).
    Filtra instrucciones del sistema que el modelo pueda devolver.
    """
    # Si es un AIMessage de LangChain, extraer el contenido directamente
    if hasattr(response, 'content'):
        content = response.content
    elif hasattr(response, 'text'):
        content = response.text
    else:
        content = str(response)
    
    # Si es una lista, unir todos los elementos
    if isinstance(content, list):
        if not content:
            return ""
        
        # Extraer strings de cada elemento
        parts = []
        for item in content:
            if isinstance(item, str):
                parts.append(item.strip())
            elif hasattr(item, 'text'):
                parts.append(str(item.text).strip())
            elif hasattr(item, 'content'):
                parts.append(str(item.content).strip())
            else:
                parts.append(str(item).strip())
        
        result = ' '.join(part for part in parts if part)
    else:
        # Si es un string, devolverlo directamente
        result = str(content).strip() if content else ""
    
    # Filtrar instrucciones del sistema que el modelo pueda devolver
    # Eliminar líneas que contengan instrucciones comunes
    lines = result.split('\n')
    filtered_lines = []
    
    for line in lines:
        line_stripped = line.strip()
        # Saltar líneas vacías o que sean solo separadores
        if not line_stripped or line_stripped in ['---', '***', '===']:
            continue
        # Saltar líneas que contengan instrucciones
        if any(keyword.lower() in line_stripped.lower() for keyword in SKIP_KEYWORDS):
            continue
        # Saltar líneas que sean listas de instrucciones (empiezan con * o -)
        if line_stripped.startswith(('*', '-', '1.', '2.', '3.', '4.', '5.')) and any(kw in line_stripped.lower() for kw in ['instrucción', 'rol', 'breve', 'emoji']):
            continue
        filtered_lines.append(line_stripped)
    
    result = ' '.join(filtered_lines).strip()
    
    # Si después de filtrar está vacío, devolver el original (puede ser que no haya instrucciones)
    if not result:
        result = str(content).strip() if isinstance(content, str) else ' '.join(str(item).strip() for item in content if item).strip()
    
    return result

def extract_verdict_content(response_content: str) -> str:
    """
    Extrae solo el veredicto del juez, filtrando cualquier mensaje anterior del debate.
    """
    # Dividir por líneas y filtrar
    lines = response_content.split('\n')
    verdict_lines = []
    skip_mode = False
    found_verdict_start = False
    
    for line in lines:
        line_stripped = line.strip()
        
        # Saltar líneas vacías
        if not line_stripped:
            continue
        
        # Si encontramos un marcador del debate, activar modo skip
        if any(marker in line_stripped for marker in DEBATE_MARKERS):
            skip_mode = True
            continue
        
        # Buscar el inicio del veredicto (puede empezar con "Veredicto", "VEREDICTO", o ser el primer contenido después de filtrar)
        if not found_verdict_start:
            # Si la línea no contiene marcadores del debate y tiene contenido sustancial, es el inicio
            if len(line_stripped) > 10 and not any(marker in line_stripped for marker in DEBATE_MARKERS):
                found_verdict_start = True
                skip_mode = False
        
        # Si estamos en modo skip, continuar
        if skip_mode:
            continue
        
        # Agregar líneas del veredicto
        verdict_lines.append(line_stripped)
    
    result = ' '.join(verdict_lines).strip()
    
    # Si no encontramos veredicto, intentar buscar desde "Veredicto" o "VEREDICTO"
    if not result or len(result) < 20:
        # Buscar desde "Veredicto" hacia adelante
        lower_content = response_content.lower()
        verdict_keywords = ['veredicto final', 'veredicto:', 'mi análisis', 'he escuchado']
        
        for keyword in verdict_keywords:
            idx = lower_content.find(keyword)
            if idx != -1:
                # Extraer desde la palabra clave hacia adelante
                result = response_content[idx:].strip()
                # Eliminar marcadores del debate que puedan estar después
                for marker in DEBATE_MARKERS:
                    marker_idx = result.find(marker)
                    if marker_idx != -1:
                        result = result[:marker_idx].strip()
                break
    
    # Si aún no tenemos resultado, usar el original pero filtrar marcadores
    if not result or len(result) < 20:
        # Último intento: usar el contenido original pero eliminar líneas con marcadores
        clean_lines = []
        for line in lines:
            line_stripped = line.strip()
            if line_stripped and not any(marker in line_stripped for marker in DEBATE_MARKERS):
                clean_lines.append(line_stripped)
        result = ' '.join(clean_lines).strip()
    
    return result if result else response_content

def get_package_version(package_name: str, import_name: str = None) -> str | None:
    """
    Obtiene la versión de un paquete instalado.
    Intenta múltiples métodos para máxima compatibilidad.
    """
    if import_name is None:
        import_name = package_name.replace('-', '_')
    
    # Método 1: importlib.metadata (Python 3.8+)
    try:
        from importlib.metadata import version
        return version(package_name)
    except:
        pass
    
    # Método 2: __version__ del módulo importado
    try:
        module = __import__(import_name)
        if hasattr(module, '__version__'):
            return module.__version__
    except:
        pass
    
    # Método 3: pkg_resources (fallback para versiones antiguas)
    try:
        import pkg_resources
        return pkg_resources.get_distribution(package_name).version
    except:
        pass
    
    # Si todo falla, intentamos importar para ver si está instalado
    try:
        __import__(import_name)
        return "instalado (versión no disponible)"
    except:
        return None
