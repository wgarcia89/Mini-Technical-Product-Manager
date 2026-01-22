# SPEC-04: Capacidad de Escritura

## Resumen

Esta especificación define la herramienta `EscritorArchivos` que permite al agente crear y modificar archivos en los repositorios de software, habilitando la capacidad de desarrollo autónomo.

---

## 1. Propósito

La capacidad de escritura permite al agente:

- Crear nuevos archivos de código
- Modificar archivos existentes
- Crear estructuras de directorios automáticamente
- Implementar cambios solicitados por el usuario

---

## 2. Consideraciones de Seguridad

### Validaciones Implementadas

| Validación | Descripción |
|------------|-------------|
| Ruta dentro del workspace | El archivo debe estar dentro de `WORKSPACE_PATH` |
| Sin path traversal | No permite `..` en las rutas |
| Repositorio válido | El repositorio debe existir |
| Extensiones permitidas | Solo extensiones de código conocidas |
| **Check de longitud** | Alerta si el contenido nuevo es >20% más corto que el original |

### Extensiones Permitidas por Defecto

```python
EXTENSIONES_PERMITIDAS = {
    '.rb', '.py', '.js', '.ts', '.jsx', '.tsx',
    '.html', '.erb', '.haml', '.slim',
    '.css', '.scss', '.sass', '.less',
    '.json', '.yml', '.yaml', '.toml',
    '.md', '.txt', '.sql',
    '.rake', '.gemspec', '.lock'
}
```

### Check de Seguridad de Longitud (IMPORTANTE)

**Problema:** Cuando el LLM reescribe archivos grandes, puede "olvidar" o truncar partes del código original.

**Solución:** Antes de sobrescribir un archivo existente, verificar si el nuevo contenido es drásticamente más corto:

```python
UMBRAL_REDUCCION_PELIGROSA = 0.20  # 20%

def _verificar_longitud_segura(self, contenido_original: str, contenido_nuevo: str) -> tuple[bool, str]:
    """
    Verifica que el contenido nuevo no sea sospechosamente más corto.
    
    Returns:
        Tupla (es_seguro, mensaje_advertencia)
    """
    len_original = len(contenido_original)
    len_nuevo = len(contenido_nuevo)
    
    if len_original == 0:
        return True, ""
    
    reduccion = (len_original - len_nuevo) / len_original
    
    if reduccion > UMBRAL_REDUCCION_PELIGROSA:
        porcentaje = int(reduccion * 100)
        return False, (
            f"ADVERTENCIA: El contenido nuevo es {porcentaje}% más corto que el original "
            f"({len_nuevo} vs {len_original} caracteres). "
            "Esto podría indicar pérdida de código. "
            "Use forzar=True para sobrescribir de todos modos."
        )
    
    return True, ""
```

---

## 3. Implementación

### Archivo `capacidades/escritura/escritor_archivos.py`

```python
"""
Módulo para escribir archivos en repositorios.
"""

import os
import logging
from typing import Optional, Set
from pathlib import Path


class EscritorArchivos:
    """
    Escribe archivos en repositorios de forma segura.
    
    Incluye validación de longitud para prevenir truncamiento accidental
    cuando el LLM reescribe archivos grandes.
    
    Args:
        ruta_base: Ruta base donde se encuentran los repositorios.
                   Por defecto usa la variable de entorno WORKSPACE_PATH.
        extensiones_permitidas: Conjunto de extensiones de archivo permitidas.
                               Si es None, permite extensiones comunes de código.
    """
    
    # Extensiones permitidas por defecto
    EXTENSIONES_POR_DEFECTO: Set[str] = {
        '.rb', '.py', '.js', '.ts', '.jsx', '.tsx',
        '.html', '.erb', '.haml', '.slim',
        '.css', '.scss', '.sass', '.less',
        '.json', '.yml', '.yaml', '.toml',
        '.md', '.txt', '.sql',
        '.rake', '.gemspec', '.lock',
        '.env', '.gitignore', '.dockerignore',
        '.sh', '.bash', '.zsh',
    }
    
    # Umbral de reducción que dispara advertencia (20%)
    UMBRAL_REDUCCION_PELIGROSA: float = 0.20
    
    def __init__(
        self,
        ruta_base: Optional[str] = None,
        extensiones_permitidas: Optional[Set[str]] = None
    ):
        self.ruta_base = ruta_base or os.getenv("WORKSPACE_PATH", "proyectos")
        self.extensiones_permitidas = extensiones_permitidas or self.EXTENSIONES_POR_DEFECTO
        self.logger = logging.getLogger(__name__)
    
    def _validar_ruta(self, repositorio: str, ruta_relativa: str) -> tuple[bool, str]:
        """
        Valida que la ruta sea segura para escribir.
        
        Args:
            repositorio: Nombre del repositorio
            ruta_relativa: Ruta relativa del archivo
            
        Returns:
            Tupla (es_valida, mensaje_error)
        """
        # Verificar path traversal
        if '..' in ruta_relativa:
            return False, "Ruta inválida: no se permite path traversal (..)"
        
        # Construir ruta completa
        ruta_completa = os.path.abspath(
            os.path.join(self.ruta_base, repositorio, ruta_relativa)
        )
        ruta_base_abs = os.path.abspath(self.ruta_base)
        
        # Verificar que está dentro del workspace
        if not ruta_completa.startswith(ruta_base_abs):
            return False, "Ruta inválida: fuera del workspace permitido"
        
        # Verificar extensión
        _, extension = os.path.splitext(ruta_relativa)
        if extension and extension.lower() not in self.extensiones_permitidas:
            return False, f"Extensión no permitida: {extension}"
        
        return True, ""
    
    def _verificar_repositorio(self, repositorio: str) -> tuple[bool, str]:
        """
        Verifica que el repositorio exista.
        
        Args:
            repositorio: Nombre del repositorio
            
        Returns:
            Tupla (existe, mensaje_error)
        """
        ruta_repositorio = os.path.join(self.ruta_base, repositorio)
        
        if not os.path.exists(ruta_repositorio):
            return False, f"Repositorio no encontrado: {repositorio}"
        
        if not os.path.isdir(ruta_repositorio):
            return False, f"No es un directorio válido: {repositorio}"
        
        return True, ""
    
    def _verificar_longitud_segura(
        self,
        contenido_original: str,
        contenido_nuevo: str
    ) -> tuple[bool, str]:
        """
        Verifica que el contenido nuevo no sea sospechosamente más corto.
        
        Previene que el LLM "olvide" partes del código al reescribir.
        
        Args:
            contenido_original: Contenido actual del archivo
            contenido_nuevo: Nuevo contenido a escribir
            
        Returns:
            Tupla (es_seguro, mensaje_advertencia)
        """
        len_original = len(contenido_original)
        len_nuevo = len(contenido_nuevo)
        
        # Si el archivo original está vacío o es muy pequeño, no hay riesgo
        if len_original < 100:
            return True, ""
        
        reduccion = (len_original - len_nuevo) / len_original
        
        if reduccion > self.UMBRAL_REDUCCION_PELIGROSA:
            porcentaje = int(reduccion * 100)
            advertencia = (
                f"ADVERTENCIA: El contenido nuevo es {porcentaje}% más corto que el original "
                f"({len_nuevo} vs {len_original} caracteres). "
                "Esto podría indicar pérdida de código. "
                "Use forzar=True para sobrescribir de todos modos."
            )
            return False, advertencia
        
        return True, ""
    
    def escribir(
        self,
        repositorio: str,
        ruta_relativa: str,
        contenido: str,
        crear_directorios: bool = True,
        forzar: bool = False
    ) -> dict:
        """
        Escribe contenido en un archivo del repositorio.
        
        Incluye verificación de longitud para prevenir truncamiento accidental.
        
        Args:
            repositorio: Nombre del repositorio
            ruta_relativa: Ruta relativa del archivo a escribir
            contenido: Contenido a escribir en el archivo
            crear_directorios: Si crear directorios intermedios automáticamente
            forzar: Si True, ignora la advertencia de reducción de longitud
            
        Returns:
            Diccionario con el resultado:
            - exito: bool indicando si la operación fue exitosa
            - mensaje: Mensaje descriptivo
            - ruta: Ruta del archivo escrito (si fue exitoso)
            - bytes_escritos: Número de bytes escritos (si fue exitoso)
            - advertencia: Mensaje de advertencia (si aplica)
            
        Ejemplo:
            escritor = EscritorArchivos()
            resultado = escritor.escribir(
                "mi-api",
                "app/services/mi_servicio.rb",
                "class MiServicio\\n  def ejecutar\\n    # código\\n  end\\nend"
            )
        """
        # Validar repositorio
        repo_valido, error_repo = self._verificar_repositorio(repositorio)
        if not repo_valido:
            self.logger.error(error_repo)
            return {
                "exito": False,
                "mensaje": error_repo,
                "ruta": None,
                "bytes_escritos": 0
            }
        
        # Validar ruta
        ruta_valida, error_ruta = self._validar_ruta(repositorio, ruta_relativa)
        if not ruta_valida:
            self.logger.error(error_ruta)
            return {
                "exito": False,
                "mensaje": error_ruta,
                "ruta": None,
                "bytes_escritos": 0
            }
        
        ruta_archivo = os.path.join(self.ruta_base, repositorio, ruta_relativa)
        
        try:
            # Crear directorios si no existen
            if crear_directorios:
                directorio = os.path.dirname(ruta_archivo)
                if directorio and not os.path.exists(directorio):
                    os.makedirs(directorio, exist_ok=True)
                    self.logger.info(f"Directorios creados: {directorio}")
            
            # Verificar si el archivo ya existe
            archivo_existia = os.path.exists(ruta_archivo)
            contenido_original = ""
            
            # CHECK DE SEGURIDAD DE LONGITUD
            if archivo_existia and not forzar:
                with open(ruta_archivo, 'r', encoding='utf-8') as archivo:
                    contenido_original = archivo.read()
                
                es_seguro, advertencia = self._verificar_longitud_segura(
                    contenido_original, contenido
                )
                
                if not es_seguro:
                    self.logger.warning(advertencia)
                    return {
                        "exito": False,
                        "mensaje": advertencia,
                        "ruta": None,
                        "bytes_escritos": 0,
                        "requiere_confirmacion": True,
                        "len_original": len(contenido_original),
                        "len_nuevo": len(contenido)
                    }
            
            # Escribir el archivo
            with open(ruta_archivo, 'w', encoding='utf-8') as archivo:
                bytes_escritos = archivo.write(contenido)
            
            accion = "actualizado" if archivo_existia else "creado"
            mensaje = f"Archivo {accion} exitosamente: {ruta_relativa}"
            self.logger.info(mensaje)
            
            return {
                "exito": True,
                "mensaje": mensaje,
                "ruta": ruta_archivo,
                "bytes_escritos": bytes_escritos
            }
            
        except PermissionError:
            error = f"Sin permisos para escribir en: {ruta_archivo}"
            self.logger.error(error)
            return {
                "exito": False,
                "mensaje": error,
                "ruta": None,
                "bytes_escritos": 0
            }
        except Exception as e:
            error = f"Error al escribir el archivo {ruta_archivo}: {e}"
            self.logger.error(error)
            return {
                "exito": False,
                "mensaje": error,
                "ruta": None,
                "bytes_escritos": 0
            }
    
    def crear_archivo(
        self,
        repositorio: str,
        ruta_relativa: str,
        contenido: str = ""
    ) -> dict:
        """
        Crea un nuevo archivo (falla si ya existe).
        
        Args:
            repositorio: Nombre del repositorio
            ruta_relativa: Ruta relativa del archivo a crear
            contenido: Contenido inicial del archivo
            
        Returns:
            Diccionario con el resultado de la operación
        """
        ruta_archivo = os.path.join(self.ruta_base, repositorio, ruta_relativa)
        
        if os.path.exists(ruta_archivo):
            return {
                "exito": False,
                "mensaje": f"El archivo ya existe: {ruta_relativa}",
                "ruta": None,
                "bytes_escritos": 0
            }
        
        return self.escribir(repositorio, ruta_relativa, contenido)
    
    def actualizar_archivo(
        self,
        repositorio: str,
        ruta_relativa: str,
        contenido: str
    ) -> dict:
        """
        Actualiza un archivo existente (falla si no existe).
        
        Args:
            repositorio: Nombre del repositorio
            ruta_relativa: Ruta relativa del archivo a actualizar
            contenido: Nuevo contenido del archivo
            
        Returns:
            Diccionario con el resultado de la operación
        """
        ruta_archivo = os.path.join(self.ruta_base, repositorio, ruta_relativa)
        
        if not os.path.exists(ruta_archivo):
            return {
                "exito": False,
                "mensaje": f"El archivo no existe: {ruta_relativa}",
                "ruta": None,
                "bytes_escritos": 0
            }
        
        return self.escribir(repositorio, ruta_relativa, contenido, crear_directorios=False)
    
    def agregar_contenido(
        self,
        repositorio: str,
        ruta_relativa: str,
        contenido: str,
        al_final: bool = True
    ) -> dict:
        """
        Agrega contenido a un archivo existente.
        
        Args:
            repositorio: Nombre del repositorio
            ruta_relativa: Ruta relativa del archivo
            contenido: Contenido a agregar
            al_final: Si True, agrega al final; si False, al inicio
            
        Returns:
            Diccionario con el resultado de la operación
        """
        ruta_archivo = os.path.join(self.ruta_base, repositorio, ruta_relativa)
        
        if not os.path.exists(ruta_archivo):
            return {
                "exito": False,
                "mensaje": f"El archivo no existe: {ruta_relativa}",
                "ruta": None,
                "bytes_escritos": 0
            }
        
        try:
            # Leer contenido existente
            with open(ruta_archivo, 'r', encoding='utf-8') as archivo:
                contenido_existente = archivo.read()
            
            # Combinar contenido
            if al_final:
                nuevo_contenido = contenido_existente + contenido
            else:
                nuevo_contenido = contenido + contenido_existente
            
            return self.escribir(repositorio, ruta_relativa, nuevo_contenido)
            
        except Exception as e:
            error = f"Error al agregar contenido: {e}"
            self.logger.error(error)
            return {
                "exito": False,
                "mensaje": error,
                "ruta": None,
                "bytes_escritos": 0
            }


# =============================================================================
# EJECUCIÓN DE PRUEBA
# =============================================================================

if __name__ == "__main__":
    escritor = EscritorArchivos()
    
    # Ejemplo de escritura
    resultado = escritor.escribir(
        "mi-proyecto",
        "app/services/ejemplo_servicio.rb",
        """class EjemploServicio
  def initialize(parametro)
    @parametro = parametro
  end

  def ejecutar
    # Lógica del servicio
    puts "Ejecutando con: #{@parametro}"
  end
end
"""
    )
    
    if resultado["exito"]:
        print(f"✓ {resultado['mensaje']}")
        print(f"  Bytes escritos: {resultado['bytes_escritos']}")
    else:
        print(f"✗ Error: {resultado['mensaje']}")
```

---

## 4. Integración con LangGraph

### Agregar al archivo `agentes/analizador.py`

```python
# Importar capacidad de escritura
from capacidades.escritura.escritor_archivos import EscritorArchivos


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


# Actualizar lista de herramientas
herramientas = [
    obtener_fecha_actual,
    obtener_repositorio_por_endpoint,
    buscar_controlador_por_ruta,
    leer_archivo,
    buscar_controlador_por_modelo,
    obtener_detalle_repositorio,
    listar_archivos_repositorio,
    escribir_archivo,  # Nueva herramienta de escritura
]
```

---

## 5. Archivo `__init__.py`

### `capacidades/escritura/__init__.py`

```python
"""
Capacidades de escritura de archivos.
"""
from .escritor_archivos import EscritorArchivos

__all__ = ['EscritorArchivos']
```

---

## 6. Ejemplos de Uso

### Crear un Nuevo Controlador

```python
escritor = EscritorArchivos()

contenido_controlador = """class Api::V2::ProductosController < ApplicationController
  before_action :set_producto, only: [:show, :update, :destroy]

  def index
    @productos = Producto.all
    render json: @productos
  end

  def show
    render json: @producto
  end

  def create
    @producto = Producto.new(producto_params)
    
    if @producto.save
      render json: @producto, status: :created
    else
      render json: @producto.errors, status: :unprocessable_entity
    end
  end

  def update
    if @producto.update(producto_params)
      render json: @producto
    else
      render json: @producto.errors, status: :unprocessable_entity
    end
  end

  def destroy
    @producto.destroy
    head :no_content
  end

  private

  def set_producto
    @producto = Producto.find(params[:id])
  end

  def producto_params
    params.require(:producto).permit(:nombre, :precio, :descripcion)
  end
end
"""

resultado = escritor.escribir(
    "todo-list-api",
    "app/controllers/api/v2/productos_controller.rb",
    contenido_controlador
)
```

### Crear un Modelo

```python
contenido_modelo = """class Producto < ApplicationRecord
  # Validaciones
  validates :nombre, presence: true, length: { maximum: 100 }
  validates :precio, presence: true, numericality: { greater_than: 0 }
  
  # Asociaciones
  belongs_to :categoria, optional: true
  has_many :imagenes, dependent: :destroy
  
  # Scopes
  scope :activos, -> { where(activo: true) }
  scope :por_categoria, ->(categoria_id) { where(categoria_id: categoria_id) }
  
  # Métodos de instancia
  def precio_formateado
    "$#{precio.round(2)}"
  end
end
"""

resultado = escritor.escribir(
    "todo-list-api",
    "app/models/producto.rb",
    contenido_modelo
)
```

### Crear un Servicio

```python
contenido_servicio = """class Servicios::ProcesadorPedidos
  def initialize(pedido)
    @pedido = pedido
  end

  def ejecutar
    return resultado_error("Pedido inválido") unless @pedido.valid?
    
    ActiveRecord::Base.transaction do
      procesar_pago
      actualizar_inventario
      enviar_notificacion
    end
    
    resultado_exitoso
  rescue StandardError => e
    resultado_error(e.message)
  end

  private

  def procesar_pago
    # Lógica de procesamiento de pago
  end

  def actualizar_inventario
    # Lógica de actualización de inventario
  end

  def enviar_notificacion
    # Lógica de envío de notificación
  end

  def resultado_exitoso
    { exito: true, mensaje: "Pedido procesado correctamente" }
  end

  def resultado_error(mensaje)
    { exito: false, mensaje: mensaje }
  end
end
"""

resultado = escritor.escribir(
    "todo-list-api",
    "app/services/servicios/procesador_pedidos.rb",
    contenido_servicio
)
```

---

## 7. Manejo de Errores

### Códigos de Error

| Error | Causa | Solución |
|-------|-------|----------|
| `Repositorio no encontrado` | El repositorio no existe en WORKSPACE_PATH | Verificar nombre del repositorio |
| `Ruta inválida: path traversal` | La ruta contiene `..` | Usar rutas relativas sin `..` |
| `Extensión no permitida` | El archivo tiene extensión no soportada | Usar extensión permitida o configurar |
| `Sin permisos para escribir` | Permisos de sistema de archivos | Verificar permisos del directorio |

### Ejemplo de Manejo de Errores

```python
resultado = escritor.escribir(repositorio, ruta, contenido)

if resultado["exito"]:
    print(f"Archivo escrito: {resultado['ruta']}")
else:
    print(f"Error: {resultado['mensaje']}")
    # Tomar acción correctiva según el error
```

---

## 8. Diagrama de Flujo

```mermaid
graph TD
    A[Inicio] --> B{¿Repositorio válido?}
    B -->|No| C[Error: Repositorio no encontrado]
    B -->|Sí| D{¿Ruta válida?}
    D -->|No| E[Error: Ruta inválida]
    D -->|Sí| F{¿Extensión permitida?}
    F -->|No| G[Error: Extensión no permitida]
    F -->|Sí| H{¿Archivo existe?}
    H -->|No| I[Crear directorios si necesario]
    H -->|Sí| J{¿Check de longitud OK?}
    J -->|No| K{¿forzar=True?}
    K -->|No| L[Error: Contenido muy corto]
    K -->|Sí| M[Escribir archivo]
    J -->|Sí| M
    I --> M
    M --> N{¿Éxito?}
    N -->|Sí| O[Retornar resultado exitoso]
    N -->|No| P[Retornar error]
```

---

## 9. Criterios de Aceptación

- [ ] La clase `EscritorArchivos` existe en `capacidades/escritura/escritor_archivos.py`
- [ ] El método `escribir()` crea y actualiza archivos correctamente
- [ ] Los directorios intermedios se crean automáticamente
- [ ] Las validaciones de seguridad funcionan correctamente:
  - [ ] No permite path traversal (`..`)
  - [ ] Verifica que la ruta esté dentro del workspace
  - [ ] Valida extensiones de archivo
  - [ ] **Check de longitud:** Alerta si contenido nuevo es >20% más corto que original
- [ ] El parámetro `forzar=True` permite ignorar la advertencia de longitud
- [ ] La herramienta está integrada en el grafo de LangGraph
- [ ] El archivo `__init__.py` exporta la clase correctamente
- [ ] El resultado incluye información útil (éxito, mensaje, bytes escritos, advertencias)

---

## 10. Estructura Final del Proyecto

Después de implementar todas las especificaciones, la estructura completa será:

```
mini-tpm/
├── agentes/
│   ├── __init__.py
│   └── analizador.py
├── capacidades/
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
├── instrucciones/
│   ├── __init__.py
│   └── analisis.py
├── utilidades/
│   └── convertidor_rutas_rails.py
├── datos/
│   ├── repositorios.json
│   └── rutas/
│       └── *.json
├── specs/
│   ├── 01-proyecto-base.md
│   ├── 02-convertidor-rutas-rails.md
│   ├── 03-capacidades-analisis.md
│   └── 04-capacidad-escritura.md
├── langgraph.json
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```
