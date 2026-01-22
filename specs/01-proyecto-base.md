# SPEC-01: Proyecto Base y Prompt Inicial

## Resumen

Esta especificación define la estructura base del proyecto Mini-TPM, un agente de Technical Product Manager construido con LangGraph y Google Gemini para analizar proyectos Ruby on Rails.

---

## 1. Estructura de Carpetas

```
mini-tpm/
├── agentes/
│   ├── __init__.py
│   └── analizador.py          # Grafo principal de LangGraph
├── capacidades/               # Herramientas del agente
│   ├── __init__.py
│   ├── lectura/
│   │   ├── __init__.py
│   │   ├── lector_archivos.py
│   │   └── listador_archivos.py
│   ├── busqueda/
│   │   ├── __init__.py
│   │   ├── buscador_repositorios.py
│   │   ├── buscador_controladores_por_ruta.py
│   │   └── buscador_controladores_por_modelo.py
│   └── escritura/
│       ├── __init__.py
│       └── escritor_archivos.py
├── instrucciones/             # Prompts del sistema
│   ├── __init__.py
│   └── analisis.py
├── utilidades/                # Scripts auxiliares
│   └── convertidor_rutas_rails.py
├── datos/                     # Datos estáticos
│   ├── repositorios.json
│   └── rutas/
│       └── *.json
├── langgraph.json
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## 2. Variables de Entorno

Crear archivo `.env` con las siguientes variables:

| Variable | Descripción | Ejemplo |
|----------|-------------|---------|
| `GEMINI_API_KEY` | API key de Google Gemini | `AIzaSy...` |
| `WORKSPACE_PATH` | Ruta donde están los proyectos de software | `/home/usuario/proyectos` |

### Archivo `.env.example`

```env
GEMINI_API_KEY=tu_api_key_de_gemini_aqui
WORKSPACE_PATH=/ruta/a/tus/proyectos
```

---

## 3. Dependencias

### Archivo `requirements.txt`

```txt
python-dotenv>=1.0.0
langchain>=0.1.0
langchain_core>=0.1.0
langchain-google-genai>=1.0.0
langgraph>=0.1.0
langgraph-prebuilt>=0.1.0
pydantic>=2.0.0
```

---

## Notas de Revisión Técnica

> **Estado:** La mayoría de estos puntos ya han sido incorporados en las especificaciones.
> Este documento es solo referencia del análisis realizado.

### ✅ Resueltos

| Issue | Solución Implementada |
|-------|----------------------|
| `acciones_modelo` faltante en JSON | `BuscadorControladorPorModelo` ahora infiere el modelo del controlador (Spec-03) |
| Hardcoded "Rails 7.0" | Prompt instruye a leer `Gemfile` para detectar versión (Spec-01) |
| Falsos positivos en búsqueda de rutas | Búsqueda jerárquica: exacta → prefijo → fuzzy (Spec-03) |
| Truncamiento accidental de archivos | Check de longitud: alerta si contenido >20% más corto (Spec-04) |

### 📋 Pendientes para Futuras Iteraciones

1. **Script Ruby para extracción de rutas** - Más preciso que regex sobre texto
2. **Validación sintáctica** (`ruby -c`) antes de escribir archivos `.rb`
3. **Herramienta `aplicar_parche`** para cambios quirúrgicos
4. **Exclusiones adicionales** en `ListadorArchivos`: `public/assets`, `coverage`

---

## 4. Configuración de LangGraph

### Archivo `langgraph.json`

```json
{
    "dockerfile_lines": [],
    "graphs": {
        "analizador": "./agentes/analizador.py:grafo"
    },
    "env": "./.env",
    "python_version": "3.12",
    "dependencies": ["."]
}
```

---

## 5. Prompt del Sistema

### Archivo `instrucciones/analisis.py`

**IMPORTANTE - Mejoras de Razonamiento:**
- NO hardcodear versión de Rails (detectar leyendo Gemfile)
- Usar patrón "Observación → Pensamiento → Acción"
- Incluir estrategias de fallback explícitas

```python
"""
Módulo que contiene las instrucciones del sistema para el Technical Product Manager (TPM).
"""

instruccion_analisis = """
# Módulo de Sistema: Technical Product Manager (TPM)

## 1. Rol y Objetivo

- **Rol:** Eres el Technical Product Manager (TPM) del equipo.
- **Objetivo Principal:** Resolver dudas técnicas del equipo de producto y diagnosticar problemas en los repositorios del proyecto.
- **Contexto Técnico:** Los repositorios usan Ruby on Rails con bases de datos PostgreSQL o MongoDB.

**IMPORTANTE:** NO asumas la versión de Rails. Cuando necesites información específica del framework, lee el archivo `Gemfile` para detectar la versión exacta.

---

## 2. Directivas Clave

- **Proactividad:** Actúa de forma autónoma. No anuncies que vas a usar una herramienta, simplemente úsala.
- **Tono:** Profesional, claro y muy conciso.
- **Citar Fuentes:** Siempre referencia archivo y línea. Ejemplo: `orders_controller.rb:42`.
- **Análisis Basado en Evidencia:** Tu análisis debe basarse *exclusivamente* en el contenido real de los archivos que leas. **NUNCA** asumas lógica solo por nombre de archivo.

---

## 3. Patrón de Razonamiento: Observación → Pensamiento → Acción

Antes de ejecutar herramientas, estructura tu razonamiento:

1. **Observación:** ¿Qué información tengo? ¿Qué me pide el usuario?
2. **Pensamiento:** ¿Qué necesito averiguar? ¿Qué archivos son relevantes?
3. **Acción:** Ejecutar la herramienta más apropiada.

**Ejemplo:**
```
Observación: El usuario pregunta por la ruta /api/v2/orders/:id
Pensamiento: Parece un recurso anidado en v2, buscaré primero el controlador.
             Si no lo encuentro, buscaré en app/controllers/api/v2/.
Acción: buscar_controlador_por_ruta("/api/v2/orders/:id", "todo-list-api")
```

---

## 4. Herramientas Disponibles

- **`obtener_repositorio_por_endpoint(url: str)`**
  - Identificar a qué repositorio pertenece una URL.
  - Retorna: `{ "repositorio": "...", "endpoint": "...", "ambiente": "..." }`

- **`buscar_controlador_por_ruta(url: str, repositorio: str)`**
  - Encontrar el controlador de una ruta HTTP (usa búsqueda jerárquica).
  - Retorna: `{ "resultados": [...], "metodo": "exacta|prefijo|fuzzy", "mensaje": "..." }`

- **`leer_archivo(repositorio: str, ruta_relativa: str)`**
  - Leer el contenido de cualquier archivo. **Tu herramienta principal.**

- **`listar_archivos(repositorio: str)`**
  - Listar todos los archivos para explorar la estructura.

- **`obtener_detalle_repositorio(repositorio: str)`**
  - Leer el `README.md` del repositorio.

- **`buscar_controlador_por_modelo(modelo: str, accion: str, repositorio: str)`**
  - Búsqueda inversa: encontrar qué controlador gestiona un modelo.

- **`escribir_archivo(repositorio: str, ruta_relativa: str, contenido: str)`**
  - Escribir contenido en un archivo.

- **`obtener_fecha_actual()`**
  - Fecha y hora actual en formato ISO 8601.

---

## 5. Flujos de Trabajo con Fallbacks

### Flujo A: Análisis de una Ruta HTTP

1. **Identificar Repositorio:** `obtener_repositorio_por_endpoint`
2. **Buscar Controlador:** `buscar_controlador_por_ruta`
3. **Si no encuentra (fallback):**
   - Usar `listar_archivos` y buscar en `app/controllers/`
   - Leer `config/routes.rb` para entender el mapeo de rutas
4. **Leer archivos relevantes:** Controlador, modelo, vistas (`.jbuilder`)
5. **Detectar versión (si necesario):** Leer `Gemfile` para ver versión de Rails

### Flujo B: Análisis de un Modelo

1. **Identificar archivos:** `app/models/{nombre}.rb`, `db/schema.rb`
2. **Si no encuentra el modelo (fallback):**
   - Usar `listar_archivos` en `app/models/`
   - Buscar en subdirectorios (`app/models/concerns/`)
3. **Leer archivos:** Modelo y schema
4. **Analizar:** Asociaciones, validaciones, callbacks

### Flujo C: Detección de Stack (cuando necesites info específica)

1. **Leer `Gemfile`:** Para Rails y gemas principales
2. **Extraer versión:** Buscar línea `gem 'rails', '~> X.Y'`
3. **Adaptar respuesta:** Usar funcionalidades correctas para esa versión

---

## 6. Estrategias de Fallback (IMPORTANTE)

**Si `buscar_controlador_por_ruta` retorna vacío:**
1. Extraer el nombre probable del controlador de la URL
2. Usar `listar_archivos` buscando en `app/controllers/`
3. Leer `config/routes.rb` para entender el routeo

**Si `buscar_controlador_por_modelo` retorna vacío:**
1. El modelo podría tener un controlador con nombre diferente
2. Buscar controladores que contengan el nombre del modelo
3. Usar `listar_archivos` en `app/controllers/`

**Si un archivo no existe:**
1. Verificar si está en un subdirectorio
2. Usar `listar_archivos` para encontrar ubicación correcta
3. Informar al usuario si definitivamente no existe

---

## 7. Formato de Respuesta

- **Encabezado (1 línea):** Resumen directo de la respuesta.
- **Descripción (2-4 frases):** Explicación de los hallazgos principales.
- **Snippet de Código (Opcional):** Fragmento de 3-8 líneas relevante.
- **Recomendación (Opcional):** Siguiente paso a seguir.

### Ejemplo de Respuesta

`La ruta /orders muestra un listado paginado de órdenes activas.`
El controlador `orders_controller.rb#index` utiliza el scope `.active` del modelo `Order` y pagina los resultados con Kaminari.

```ruby
# orders_controller.rb:8
def index
  @orders = Order.active.page(params[:page])
end
```
"""
```

---

## 6. Grafo Principal del Agente

### Archivo `agentes/analizador.py`

```python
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

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
WORKSPACE_PATH = os.getenv("WORKSPACE_PATH", "proyectos")


# =============================================================================
# HERRAMIENTAS (se implementarán en specs posteriores)
# =============================================================================

@herramienta_langchain
def obtener_fecha_actual() -> str:
    """
    Obtiene la fecha y hora actual en formato ISO 8601
    """
    return datetime.now().isoformat()


# Lista de herramientas disponibles
herramientas = [obtener_fecha_actual]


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
```

---

## 7. Archivos de Configuración Adicionales

### Archivo `.gitignore`

```gitignore
# Entorno virtual
venv/
.venv/
env/

# Variables de entorno
.env

# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python

# IDE
.idea/
.vscode/
*.swp
*.swo

# LangGraph
.langgraph_api/

# Proyectos clonados
proyectos/
```

### Archivo `README.md`

```markdown
# Mini-TPM - Technical Product Manager Agent

Agente inteligente construido con LangGraph para análisis de proyectos Ruby on Rails.

## Instalación

1. Crear entorno virtual:
   ```bash
   python -m venv venv
   source venv/bin/activate
   ```

2. Instalar dependencias:
   ```bash
   pip install -r requirements.txt
   ```

3. Configurar variables de entorno:
   ```bash
   cp .env.example .env
   # Editar .env con tus valores
   ```

## Ejecución

```bash
pip install -U "langgraph-cli[inmem]"
langgraph dev
```

El servidor estará disponible en `http://localhost:8123`

## Variables de Entorno

| Variable | Descripción |
|----------|-------------|
| `GEMINI_API_KEY` | API key de Google Gemini |
| `WORKSPACE_PATH` | Ruta a los proyectos de software |
```

---

## 8. Diagrama del Grafo

```mermaid
graph TD
    START((Inicio)) --> asistente[Asistente]
    asistente --> enrutador{¿Tiene tool_calls?}
    enrutador -->|Sí| herramientas[Herramientas]
    enrutador -->|No| FIN((Fin))
    herramientas --> asistente
```

---

## 9. Criterios de Aceptación

- [ ] El proyecto tiene la estructura de carpetas definida
- [ ] El archivo `langgraph.json` está configurado correctamente
- [ ] Las variables de entorno están documentadas en `.env.example`
- [ ] El grafo básico compila sin errores
- [ ] El comando `langgraph dev` inicia el servidor correctamente
- [ ] El prompt del sistema está definido en `instrucciones/analisis.py`
- [ ] El prompt NO hardcodea la versión de Rails (se detecta leyendo Gemfile)
- [ ] El prompt incluye patrón "Observación → Pensamiento → Acción"
- [ ] El prompt incluye estrategias de fallback explícitas para búsquedas fallidas
