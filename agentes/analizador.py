import os
from dotenv import load_dotenv
from typing import Literal
from datetime import datetime

from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import START, END, StateGraph, MessagesState
from langgraph.prebuilt import ToolNode
from langchain_core.tools import tool as herramienta_langchain
from langchain_core.messages import SystemMessage, AIMessage

from instrucciones.analisis import instruccion_analisis

# Importar las capacidades
from capacidades.lectura.lector_archivos import LectorArchivos
from capacidades.lectura.listador_archivos import ListadorArchivos
from capacidades.busqueda.buscador_repositorios import BuscadorRepositorios
from capacidades.busqueda.buscador_controladores_por_ruta import BuscadorControladorPorRuta
from capacidades.busqueda.buscador_controladores_por_modelo import BuscadorControladorPorModelo
from capacidades.escritura.escritor_archivos import EscritorArchivos

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
WORKSPACE_PATH = os.getenv("WORKSPACE_PATH", "proyectos")


# =============================================================================
# HERRAMIENTAS DE ANÁLISIS
# =============================================================================

@herramienta_langchain
def obtener_fecha_actual() -> str:
    """
    Obtiene la fecha y hora actual en formato ISO 8601
    """
    return datetime.now().isoformat()


@herramienta_langchain
def listar_repositorios() -> list:
    """
    Lista todos los repositorios configurados en el sistema.

    Returns:
        Lista de diccionarios con información de cada repositorio:
        - repositorio: Nombre del repositorio
        - endpoint: Endpoint del servicio
        - ambiente: Ambiente (local, produccion, etc.)
    """
    buscador = BuscadorRepositorios()
    return buscador.listar_repositorios()


@herramienta_langchain
def obtener_repositorio_por_endpoint(url: str) -> dict:
    """
    Obtiene el repositorio que corresponde a una URL o endpoint.

    Args:
        url: URL del servicio o endpoint.

    Returns:
        { "repositorio": "", "endpoint": "", "ambiente": "" }
    """
    buscador = BuscadorRepositorios()
    return buscador.obtener_repositorio_por_endpoint(url)


@herramienta_langchain
def buscar_controlador_por_ruta(url: str, repositorio: str) -> dict:
    """
    Busca el controlador que maneja una ruta URL.
    
    Usa búsqueda jerárquica: exacta → prefijo → fuzzy
    para evitar falsos positivos.

    Args:
        url: Ruta URL a buscar.
        repositorio: Nombre del repositorio.

    Returns:
        Diccionario con:
        - resultados: Lista de rutas encontradas
        - metodo: Método de búsqueda usado ('exacta', 'prefijo', 'fuzzy')
        - mensaje: Descripción del resultado
    """
    buscador = BuscadorControladorPorRuta(repositorio)
    return buscador.buscar(url)


@herramienta_langchain
def leer_archivo(repositorio: str, ruta_relativa: str) -> str:
    """
    Lee el contenido de un archivo en el repositorio especificado.
    
    Args:
        repositorio: Nombre del repositorio
        ruta_relativa: Ruta relativa del archivo a leer
        
    Returns:
        El contenido del archivo como string, None si no se encuentra
    """
    lector = LectorArchivos()
    return lector.leer(repositorio, ruta_relativa)


@herramienta_langchain
def buscar_controlador_por_modelo(modelo: str, accion: str, repositorio: str) -> list:
    """
    Busca el controlador que maneja un modelo y acción específicos.

    Args:
        modelo: Nombre del modelo (ej: reservation)
        accion: Acción del modelo (ej: index, show, create)
        repositorio: Nombre del repositorio

    Returns:
        Lista con: verbo, ruta, controlador, accion, ruta_archivo
    """
    buscador = BuscadorControladorPorModelo(repositorio)
    return buscador.buscar_por_modelo_accion(modelo, accion)


@herramienta_langchain
def obtener_detalle_repositorio(repositorio: str) -> str:
    """
    Lee el README.md del repositorio para obtener información general.
    
    Args:
        repositorio: Nombre del repositorio
        
    Returns:
        Contenido del README.md
    """
    lector = LectorArchivos()
    return lector.leer(repositorio, "README.md")


@herramienta_langchain
def listar_archivos_repositorio(repositorio: str) -> str:
    """
    Lista todos los archivos del repositorio.
    
    Args:
        repositorio: Nombre del repositorio
        
    Returns:
        Lista de archivos separados por saltos de línea
    """
    listador = ListadorArchivos()
    archivos = listador.listar_archivos(
        repositorio,
        excluir_directorios=["migrate", "vendor", "tmp", "log", "spec", "node_modules"]
    )
    return "\n".join(archivos) if archivos else ""


@herramienta_langchain
def escribir_archivo(repositorio: str, ruta_relativa: str, contenido: str) -> dict:
    """
    Escribe contenido en un archivo del repositorio especificado.
    
    Args:
        repositorio: Nombre del repositorio donde escribir
        ruta_relativa: Ruta relativa del archivo a escribir
        contenido: Contenido completo a escribir en el archivo
        
    Returns:
        Diccionario con:
        - exito: bool indicando si la operación fue exitosa
        - mensaje: Mensaje descriptivo del resultado
        - ruta: Ruta del archivo escrito
        - bytes_escritos: Número de bytes escritos
        
    Ejemplo:
        escribir_archivo(
            "mi-api",
            "app/services/nuevo_servicio.rb",
            "class NuevoServicio\\n  def ejecutar\\n  end\\nend"
        )
    """
    escritor = EscritorArchivos()
    return escritor.escribir(repositorio, ruta_relativa, contenido)


# Lista de herramientas disponibles
herramientas = [
    obtener_fecha_actual,
    listar_repositorios,
    obtener_repositorio_por_endpoint,
    buscar_controlador_por_ruta,
    leer_archivo,
    buscar_controlador_por_modelo,
    obtener_detalle_repositorio,
    listar_archivos_repositorio,
    escribir_archivo,
]


# =============================================================================
# NODO ENRUTADOR
# =============================================================================

def nodo_enrutador(estado) -> Literal["herramientas", "__end__"]:
    """
    Determina si el agente debe ejecutar herramientas o finalizar.
    """
    mensajes = estado.get("messages")
    if not mensajes:
        return END
    
    ultimo_mensaje = mensajes[-1]
    if ultimo_mensaje.tool_calls:
        return "herramientas"
    return END


# =============================================================================
# NORMALIZADOR DE MENSAJES
# =============================================================================

def normalizar_mensaje_ia(mensaje: AIMessage) -> AIMessage:
    """
    Normaliza el contenido del mensaje AI cuando viene como array mixto
    (típico del streaming de Gemini) concatenando todas las partes de texto.
    """
    contenido = mensaje.content
    
    if isinstance(contenido, str):
        return mensaje
    
    if isinstance(contenido, list):
        partes_texto = []
        for parte in contenido:
            if isinstance(parte, str):
                partes_texto.append(parte)
            elif isinstance(parte, dict) and parte.get("type") == "text":
                partes_texto.append(parte.get("text", ""))
        
        return AIMessage(
            content="".join(partes_texto),
            tool_calls=mensaje.tool_calls,
            invalid_tool_calls=mensaje.invalid_tool_calls,
            usage_metadata=mensaje.usage_metadata,
            response_metadata=mensaje.response_metadata,
            id=mensaje.id,
            name=mensaje.name,
        )
    
    return mensaje


# =============================================================================
# NODO ASISTENTE
# =============================================================================

mensaje_sistema = SystemMessage(content=instruccion_analisis)
llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",
    api_key=GEMINI_API_KEY,
    temperature=0
)
llm_con_herramientas = llm.bind_tools(herramientas)


def asistente(estado: MessagesState):
    """
    Nodo principal del asistente que procesa mensajes y genera respuestas.
    """
    respuesta = llm_con_herramientas.invoke([mensaje_sistema] + estado["messages"])
    respuesta_normalizada = normalizar_mensaje_ia(respuesta)
    return {"messages": [respuesta_normalizada]}


# =============================================================================
# CONSTRUCCIÓN DEL GRAFO
# =============================================================================

constructor = StateGraph(MessagesState)

# Definir nodos
constructor.add_node("asistente", asistente)
constructor.add_node("herramientas", ToolNode(herramientas))

# Definir aristas
constructor.add_edge(START, "asistente")
constructor.add_conditional_edges(
    "asistente",
    nodo_enrutador,
    ["herramientas", END]
)
constructor.add_edge("herramientas", "asistente")

# Compilar grafo
grafo = constructor.compile()
