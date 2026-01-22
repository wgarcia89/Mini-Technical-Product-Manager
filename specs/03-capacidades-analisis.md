# SPEC-03: Capacidades de Análisis

## Resumen

Esta especificación define las 8 herramientas principales para que el agente pueda analizar proyectos de software: lectura de archivos, listado de archivos, búsqueda de repositorios y búsqueda de controladores.

**Estado**: ✅ **IMPLEMENTADO** (Enero 2026)

---

## 1. Visión General

| Clase | Ubicación | Propósito |
|-------|-----------|-----------|
| `LectorArchivos` | `capacidades/lectura/lector_archivos.py` | Leer contenido de archivos |
| `ListadorArchivos` | `capacidades/lectura/listador_archivos.py` | Listar archivos y directorios |
| `BuscadorRepositorios` | `capacidades/busqueda/buscador_repositorios.py` | Encontrar repositorio por endpoint |
| `BuscadorControladorPorRuta` | `capacidades/busqueda/buscador_controladores_por_ruta.py` | Buscar controlador por URL |
| `BuscadorControladorPorModelo` | `capacidades/busqueda/buscador_controladores_por_modelo.py` | Buscar controlador por modelo/acción |

---

## 2. LectorArchivos

### Archivo `capacidades/lectura/lector_archivos.py`

```python
"""
Módulo para leer archivos de repositorios.
"""

import os
import logging
from typing import Optional


class LectorArchivos:
    """
    Lee archivos desde un repositorio específico.
    
    Args:
        ruta_base: Ruta base donde se encuentran los repositorios.
                   Por defecto usa la variable de entorno WORKSPACE_PATH.
    """
    
    def __init__(self, ruta_base: Optional[str] = None):
        self.ruta_base = ruta_base or os.getenv("WORKSPACE_PATH", "proyectos")
        self.logger = logging.getLogger(__name__)
    
    def leer(self, repositorio: str, ruta_relativa: str) -> Optional[str]:
        """
        Lee el contenido de un archivo en el repositorio especificado.
        
        Args:
            repositorio: Nombre del repositorio donde se encuentra el archivo
            ruta_relativa: Ruta relativa del archivo a leer
            
        Returns:
            El contenido del archivo como string, None si no se encuentra
            
        Ejemplo:
            lector = LectorArchivos()
            contenido = lector.leer("mi-api", "app/controllers/users_controller.rb")
        """
        ruta_archivo = os.path.join(self.ruta_base, repositorio, ruta_relativa)
        
        if not os.path.exists(ruta_archivo):
            self.logger.error(f"Archivo no encontrado: {ruta_archivo}")
            return None
        
        try:
            with open(ruta_archivo, 'r', encoding='utf-8') as archivo:
                return archivo.read()
        except Exception as e:
            self.logger.error(f"Error al leer el archivo {ruta_archivo}: {e}")
            return None
    
    def leer_desde_base(self, ruta_relativa: str) -> Optional[str]:
        """
        Lee el contenido de un archivo directamente desde la ruta base.
        
        Args:
            ruta_relativa: Ruta relativa del archivo a leer desde la ruta base
            
        Returns:
            El contenido del archivo como string, None si no se encuentra
        """
        ruta_archivo = os.path.join(self.ruta_base, ruta_relativa)
        
        if not os.path.exists(ruta_archivo):
            self.logger.error(f"Archivo no encontrado: {ruta_archivo}")
            return None
        
        try:
            with open(ruta_archivo, 'r', encoding='utf-8') as archivo:
                return archivo.read()
        except Exception as e:
            self.logger.error(f"Error al leer el archivo {ruta_archivo}: {e}")
            return None


# =============================================================================
# EJECUCIÓN DE PRUEBA
# =============================================================================

if __name__ == "__main__":
    lector = LectorArchivos()
    contenido = lector.leer("todo-list-api", "README.md")
    if contenido:
        print(contenido[:500])
```

---

## 3. ListadorArchivos

### Archivo `capacidades/lectura/listador_archivos.py`

```python
"""
Módulo para listar archivos y directorios de repositorios.
"""

import os
import logging
from typing import List, Optional, Dict, Any


class ListadorArchivos:
    """
    Lista archivos y directorios de un repositorio específico.
    
    Args:
        ruta_base: Ruta base donde se encuentran los repositorios.
                   Por defecto usa la variable de entorno WORKSPACE_PATH.
    """
    
    def __init__(self, ruta_base: Optional[str] = None):
        self.ruta_base = ruta_base or os.getenv("WORKSPACE_PATH", "proyectos")
        self.logger = logging.getLogger(__name__)
    
    def listar_archivos(
        self,
        repositorio: str,
        directorio: str = "",
        incluir_ocultos: bool = False,
        excluir_directorios: Optional[List[str]] = None
    ) -> Optional[List[str]]:
        """
        Lista todos los archivos en un directorio del repositorio.
        
        Args:
            repositorio: Nombre del repositorio
            directorio: Subdirectorio dentro del repositorio (por defecto: raíz)
            incluir_ocultos: Si incluir archivos que empiezan con punto
            excluir_directorios: Lista de directorios a excluir de la búsqueda
            
        Returns:
            Lista de rutas relativas de archivos, None si hay error
            
        Ejemplo:
            listador = ListadorArchivos()
            archivos = listador.listar_archivos(
                "mi-api",
                directorio="app/controllers",
                excluir_directorios=["concerns"]
            )
        """
        if excluir_directorios is None:
            excluir_directorios = []
        
        ruta_repositorio = os.path.join(self.ruta_base, repositorio, directorio)
        
        if not os.path.exists(ruta_repositorio):
            self.logger.error(f"Repositorio o directorio no encontrado: {ruta_repositorio}")
            return None
        
        try:
            archivos = []
            for raiz, dirs, ficheros in os.walk(ruta_repositorio):
                # Filtrar directorios excluidos
                dirs[:] = [d for d in dirs if d not in excluir_directorios]
                
                # Filtrar archivos y directorios ocultos
                if not incluir_ocultos:
                    ficheros = [f for f in ficheros if not f.startswith('.')]
                    dirs[:] = [d for d in dirs if not d.startswith('.')]
                
                for fichero in ficheros:
                    ruta_completa = os.path.join(raiz, fichero)
                    ruta_relativa = os.path.relpath(
                        ruta_completa,
                        os.path.join(self.ruta_base, repositorio)
                    )
                    archivos.append(ruta_relativa)
            
            return sorted(archivos)
        except Exception as e:
            self.logger.error(f"Error al listar archivos en {ruta_repositorio}: {e}")
            return None
    
    def listar_directorios(
        self,
        repositorio: str,
        directorio: str = "",
        incluir_ocultos: bool = False,
        excluir_directorios: Optional[List[str]] = None
    ) -> Optional[List[str]]:
        """
        Lista los subdirectorios inmediatos de un directorio del repositorio.
        
        Args:
            repositorio: Nombre del repositorio
            directorio: Subdirectorio dentro del repositorio (por defecto: raíz)
            incluir_ocultos: Si incluir directorios que empiezan con punto
            excluir_directorios: Lista de directorios a excluir
            
        Returns:
            Lista de nombres de subdirectorios, None si hay error
        """
        if excluir_directorios is None:
            excluir_directorios = []
        
        ruta_repositorio = os.path.join(self.ruta_base, repositorio, directorio)
        
        if not os.path.exists(ruta_repositorio):
            self.logger.error(f"Repositorio o directorio no encontrado: {ruta_repositorio}")
            return None
        
        try:
            directorios = []
            for raiz, dirs, _ in os.walk(ruta_repositorio):
                # Filtrar directorios ocultos
                if not incluir_ocultos:
                    dirs[:] = [d for d in dirs if not d.startswith('.')]
                
                # Filtrar directorios excluidos
                dirs[:] = [d for d in dirs if d not in excluir_directorios]
                
                for nombre_dir in dirs:
                    ruta_completa = os.path.join(raiz, nombre_dir)
                    ruta_relativa = os.path.relpath(
                        ruta_completa,
                        os.path.join(self.ruta_base, repositorio)
                    )
                    directorios.append(ruta_relativa)
                
                # Solo procesar el primer nivel
                break
            
            return sorted(directorios)
        except Exception as e:
            self.logger.error(f"Error al listar directorios en {ruta_repositorio}: {e}")
            return None
    
    def obtener_conteo_archivos(
        self,
        repositorio: str,
        directorio: str = "",
        incluir_ocultos: bool = False
    ) -> Optional[int]:
        """
        Obtiene el número total de archivos en un repositorio o directorio.
        
        Args:
            repositorio: Nombre del repositorio
            directorio: Subdirectorio dentro del repositorio (por defecto: raíz)
            incluir_ocultos: Si incluir archivos ocultos en el conteo
            
        Returns:
            Número de archivos, None si hay error
        """
        archivos = self.listar_archivos(repositorio, directorio, incluir_ocultos)
        return len(archivos) if archivos is not None else None
    
    def obtener_info_repositorio(self, repositorio: str) -> Optional[Dict[str, Any]]:
        """
        Obtiene información general del repositorio.
        
        Args:
            repositorio: Nombre del repositorio
            
        Returns:
            Diccionario con información del repositorio:
            - nombre: Nombre del repositorio
            - ruta: Ruta absoluta
            - total_archivos: Número total de archivos
            - total_directorios: Número total de directorios
            - extensiones: Diccionario con conteo por extensión
        """
        ruta_repositorio = os.path.join(self.ruta_base, repositorio)
        
        if not os.path.exists(ruta_repositorio):
            self.logger.error(f"Repositorio no encontrado: {ruta_repositorio}")
            return None
        
        try:
            total_archivos = 0
            total_directorios = 0
            extensiones = {}
            
            for raiz, dirs, ficheros in os.walk(ruta_repositorio):
                total_directorios += len(dirs)
                total_archivos += len(ficheros)
                
                for fichero in ficheros:
                    _, extension = os.path.splitext(fichero)
                    extension = extension.lower() if extension else 'sin_extension'
                    extensiones[extension] = extensiones.get(extension, 0) + 1
            
            return {
                'nombre': repositorio,
                'ruta': ruta_repositorio,
                'total_archivos': total_archivos,
                'total_directorios': total_directorios,
                'extensiones': extensiones
            }
        except Exception as e:
            self.logger.error(f"Error al obtener información del repositorio {repositorio}: {e}")
            return None


# =============================================================================
# EJECUCIÓN DE PRUEBA
# =============================================================================

if __name__ == "__main__":
    listador = ListadorArchivos()
    
    # Listar archivos excluyendo directorios comunes
    archivos = listador.listar_archivos(
        "todo-list-api",
        excluir_directorios=["migrate", "vendor", "tmp", "log", "spec", "node_modules"]
    )
    
    if archivos:
        print(f"Archivos encontrados: {len(archivos)}")
        for archivo in archivos[:10]:
            print(f"  - {archivo}")
```

---

## 4. BuscadorRepositorios

### Archivo `capacidades/busqueda/buscador_repositorios.py`

```python
"""
Módulo para buscar repositorios por endpoint o URL.
"""

import os
import json
from typing import Optional, Dict, Any, List


class BuscadorRepositorios:
    """
    Busca repositorios basándose en el endpoint o URL del servicio.
    
    Args:
        ruta_datos: Ruta al archivo JSON con la configuración de repositorios.
                    Por defecto: "datos/repositorios.json"
    """
    
    def __init__(self, ruta_datos: str = "datos/repositorios.json"):
        self.ruta_datos = ruta_datos
        self.repositorios = self._cargar_repositorios()
    
    def _cargar_repositorios(self) -> Dict[str, Any]:
        """
        Carga los datos de repositorios desde el archivo JSON.
        
        Returns:
            Diccionario con los datos de repositorios
        """
        try:
            with open(self.ruta_datos, 'r', encoding='utf-8') as archivo:
                return json.load(archivo)
        except Exception as e:
            print(f"Error al cargar repositorios: {e}")
            return {"repositorios": []}
    
    def _limpiar_url(self, url: str) -> str:
        """
        Limpia la URL removiendo el protocolo http:// o https://
        
        Args:
            url: URL a limpiar
            
        Returns:
            URL sin protocolo
        """
        if url.startswith('http://'):
            return url[7:]
        elif url.startswith('https://'):
            return url[8:]
        return url
    
    def obtener_repositorio_por_endpoint(self, url: str) -> Optional[Dict[str, str]]:
        """
        Busca el repositorio que corresponde a una URL o endpoint.
        
        Args:
            url: URL del servicio o endpoint
            
        Returns:
            Diccionario con información del repositorio:
            - repositorio: Nombre del repositorio
            - endpoint: Endpoint configurado
            - ambiente: Ambiente (produccion, pre-produccion, etc.)
            
        Ejemplo:
            buscador = BuscadorRepositorios()
            info = buscador.obtener_repositorio_por_endpoint("https://api.local/api/orders")
            # Retorna: {"repositorio": "todo-list-api", "endpoint": "api.local", "ambiente": "local"}
        """
        url_limpia = self._limpiar_url(url)
        
        for repo in self.repositorios.get('repositorios', []):
            endpoint = repo.get('endpoint', '')
            if endpoint in url_limpia:
                return {
                    "repositorio": repo.get('repositorio'),
                    "endpoint": repo.get('endpoint'),
                    "ambiente": repo.get('ambiente')
                }
        
        return None
    
    def listar_repositorios(self) -> List[Dict[str, str]]:
        """
        Lista todos los repositorios configurados.
        
        Returns:
            Lista de diccionarios con la información de cada repositorio
        """
        return self.repositorios.get('repositorios', [])
    
    def obtener_repositorio_por_nombre(self, nombre: str) -> Optional[Dict[str, str]]:
        """
        Busca un repositorio por su nombre.
        
        Args:
            nombre: Nombre del repositorio
            
        Returns:
            Diccionario con información del repositorio, None si no se encuentra
        """
        for repo in self.repositorios.get('repositorios', []):
            if repo.get('repositorio') == nombre:
                return repo
        return None


# =============================================================================
# EJECUCIÓN DE PRUEBA
# =============================================================================

if __name__ == "__main__":
    buscador = BuscadorRepositorios()
    
    # Buscar por URL
    resultado = buscador.obtener_repositorio_por_endpoint("https://api.local/api/orders")
    if resultado:
        print(f"Repositorio encontrado: {resultado}")
    
    # Listar todos
    print("\nRepositorios configurados:")
    for repo in buscador.listar_repositorios()[:5]:
        print(f"  - {repo.get('repositorio')}: {repo.get('endpoint')}")
```

### Archivo de Datos `datos/repositorios.json`

```json
{
  "repositorios": [
    { "repositorio": "todo-list-api", "endpoint": "api.local", "ambiente": "local" }
  ]
}
```

**Nota**: Configurar aquí todos los repositorios del workspace, incluyendo endpoint y ambiente.

---

## 5. BuscadorControladorPorRuta

### Archivo `capacidades/busqueda/buscador_controladores_por_ruta.py`

**IMPORTANTE:** Implementa búsqueda jerárquica para evitar falsos positivos:
1. Coincidencia exacta
2. Coincidencia por prefijo (común en APIs REST)
3. Coincidencia fuzzy (último recurso)

```python
"""
Módulo para buscar controladores por ruta URL.

Implementa búsqueda jerárquica para mayor precisión:
1. Exacta → 2. Prefijo → 3. Fuzzy
"""

import json
import re
import difflib
from typing import List, Dict, Any, Optional


class BuscadorControladorPorRuta:
    """
    Busca controladores que coincidan con una ruta URL.
    
    Usa búsqueda jerárquica para evitar falsos positivos:
    - Primero intenta coincidencia exacta
    - Luego coincidencia por prefijo
    - Solo usa fuzzy matching como último recurso
    
    Args:
        repositorio: Nombre del repositorio
        ruta_datos: Directorio base de los archivos de rutas
    """
    
    def __init__(self, repositorio: str, ruta_datos: str = "datos/rutas"):
        archivo_json = f"{ruta_datos}/{repositorio}.json"
        try:
            with open(archivo_json, 'r', encoding='utf-8') as archivo:
                self.rutas = json.load(archivo)
        except FileNotFoundError:
            print(f"Archivo de rutas no encontrado: {archivo_json}")
            self.rutas = []
        except Exception as e:
            print(f"Error al cargar rutas: {e}")
            self.rutas = []
    
    def _normalizar_ruta(self, ruta: str) -> str:
        """
        Normaliza una ruta para comparación.
        
        - Remueve parámetros de formato (.:format)
        - Remueve query strings
        - Remueve trailing slashes
        """
        ruta_norm = re.sub(r'\(\.:format\)', '', ruta)
        ruta_norm = re.sub(r'\?.*$', '', ruta_norm)
        ruta_norm = ruta_norm.rstrip('/')
        return ruta_norm
    
    def _extraer_segmentos(self, ruta: str) -> List[str]:
        """Extrae los segmentos de una ruta (sin parámetros dinámicos)."""
        ruta_norm = self._normalizar_ruta(ruta)
        segmentos = [s for s in ruta_norm.split('/') if s and not s.startswith(':')]
        return segmentos
    
    def buscar(
        self,
        entrada: str,
        max_resultados: int = 5
    ) -> Dict[str, Any]:
        """
        Busca rutas usando estrategia jerárquica.
        
        Orden de búsqueda:
        1. Coincidencia exacta (normalizada)
        2. Coincidencia por prefijo
        3. Coincidencia fuzzy (último recurso)
        
        Args:
            entrada: URL o ruta a buscar
            max_resultados: Número máximo de resultados
            
        Returns:
            Diccionario con:
            - resultados: Lista de rutas encontradas
            - metodo: Método de búsqueda usado ('exacta', 'prefijo', 'fuzzy')
            - mensaje: Descripción del resultado
        """
        entrada_norm = self._normalizar_ruta(entrada)
        
        # 1. Búsqueda exacta
        resultado_exacto = self._buscar_exacta(entrada_norm)
        if resultado_exacto:
            return {
                "resultados": [resultado_exacto],
                "metodo": "exacta",
                "mensaje": "Coincidencia exacta encontrada"
            }
        
        # 2. Búsqueda por prefijo
        resultados_prefijo = self._buscar_por_prefijo(entrada_norm, max_resultados)
        if resultados_prefijo:
            return {
                "resultados": resultados_prefijo,
                "metodo": "prefijo",
                "mensaje": f"{len(resultados_prefijo)} rutas coinciden por prefijo"
            }
        
        # 3. Búsqueda fuzzy (último recurso)
        resultados_fuzzy = self._buscar_fuzzy(entrada_norm, max_resultados)
        if resultados_fuzzy:
            return {
                "resultados": resultados_fuzzy,
                "metodo": "fuzzy",
                "mensaje": f"{len(resultados_fuzzy)} rutas similares (aproximadas)"
            }
        
        return {
            "resultados": [],
            "metodo": "ninguno",
            "mensaje": f"No se encontraron rutas para: {entrada}"
        }
    
    def _buscar_exacta(self, entrada_norm: str) -> Optional[Dict[str, Any]]:
        """Busca coincidencia exacta (normalizada)."""
        for ruta in self.rutas:
            ruta_norm = self._normalizar_ruta(ruta['ruta'])
            if ruta_norm == entrada_norm:
                return ruta
        return None
    
    def _buscar_por_prefijo(
        self,
        entrada_norm: str,
        max_resultados: int
    ) -> List[Dict[str, Any]]:
        """
        Busca rutas que compartan el mismo prefijo.
        
        Útil para APIs REST donde /api/users coincide con /api/users/:id
        """
        resultados = []
        segmentos_entrada = self._extraer_segmentos(entrada_norm)
        
        if not segmentos_entrada:
            return []
        
        for ruta in self.rutas:
            ruta_norm = self._normalizar_ruta(ruta['ruta'])
            segmentos_ruta = self._extraer_segmentos(ruta['ruta'])
            
            # Verificar si los segmentos de entrada son prefijo de los de la ruta
            if len(segmentos_entrada) <= len(segmentos_ruta):
                es_prefijo = all(
                    se == sr for se, sr in zip(segmentos_entrada, segmentos_ruta)
                )
                if es_prefijo:
                    resultados.append(ruta)
            
            # También verificar el caso inverso (ruta es prefijo de entrada)
            elif len(segmentos_ruta) <= len(segmentos_entrada):
                es_prefijo = all(
                    se == sr for se, sr in zip(segmentos_ruta, segmentos_entrada)
                )
                if es_prefijo:
                    resultados.append(ruta)
            
            if len(resultados) >= max_resultados:
                break
        
        return resultados
    
    def _buscar_fuzzy(
        self,
        entrada_norm: str,
        max_resultados: int
    ) -> List[Dict[str, Any]]:
        """Búsqueda fuzzy usando difflib (último recurso)."""
        rutas_normalizadas = [self._normalizar_ruta(r['ruta']) for r in self.rutas]
        
        coincidencias = difflib.get_close_matches(
            entrada_norm,
            rutas_normalizadas,
            n=max_resultados,
            cutoff=0.6  # Umbral más alto para reducir falsos positivos
        )
        
        resultados = []
        for ruta in self.rutas:
            if self._normalizar_ruta(ruta['ruta']) in coincidencias:
                resultados.append(ruta)
        
        return resultados
    
    # Mantener método legacy para compatibilidad
    def buscar_ruta_similar(
        self,
        entrada: str,
        campo: str = 'ruta',
        max_resultados: int = 3
    ) -> List[Dict[str, Any]]:
        """
        Método de compatibilidad. Usa el nuevo método `buscar()` internamente.
        """
        resultado = self.buscar(entrada, max_resultados)
        return resultado.get("resultados", [])
    
    def buscar_ruta_exacta(self, ruta_url: str) -> Optional[Dict[str, Any]]:
        """Busca una ruta que coincida exactamente."""
        return self._buscar_exacta(self._normalizar_ruta(ruta_url))
    
    def buscar_por_controlador(self, nombre_controlador: str) -> List[Dict[str, Any]]:
        """Busca todas las rutas de un controlador específico."""
        return [r for r in self.rutas if r['controlador'] == nombre_controlador]


# =============================================================================
# EJECUCIÓN DE PRUEBA
# =============================================================================

if __name__ == "__main__":
    buscador = BuscadorControladorPorRuta("todo-list-api")
    
    entrada = input("Escribe la ruta que buscas: ").strip()
    resultado = buscador.buscar(entrada)
    
    print(f"\nMétodo: {resultado['metodo']}")
    print(f"Mensaje: {resultado['mensaje']}")
    print("\nRutas encontradas:")
    for r in resultado['resultados']:
        print(f"  {r['verbo']:6} {r['ruta']:50} -> {r['controlador']}#{r['accion']}")
```

---

## 6. BuscadorControladorPorModelo

### Archivo `capacidades/busqueda/buscador_controladores_por_modelo.py`

**IMPORTANTE - Solución al Bloqueante Crítico:**

El JSON de rutas (Spec-02) NO incluye el campo `acciones_modelo`. Esta clase
infiere el modelo en tiempo de ejecución a partir del nombre del controlador,
eliminando la dependencia del campo inexistente.

```python
"""
Módulo para buscar controladores por modelo y acción.

NOTA: Este módulo NO depende del campo 'acciones_modelo' en el JSON.
Infiere el modelo en tiempo de ejecución parseando el nombre del controlador.

Ejemplo de inferencia:
- "api/users" → modelo "user"
- "admin/product_categories" → modelo "product_category"
- "v2/order_items" → modelo "order_item"
"""

import json
from typing import List, Dict, Any, Optional


class BuscadorControladorPorModelo:
    """
    Busca controladores que manejan un modelo y acción específicos.
    
    Infiere el modelo en tiempo de ejecución a partir del nombre del controlador,
    por lo que NO requiere que el JSON tenga un campo 'acciones_modelo'.
    
    Args:
        repositorio: Nombre del repositorio
        ruta_datos: Directorio base de los archivos de rutas
    """
    
    def __init__(self, repositorio: str, ruta_datos: str = "datos/rutas"):
        archivo_json = f"{ruta_datos}/{repositorio}.json"
        try:
            with open(archivo_json, 'r', encoding='utf-8') as archivo:
                self.rutas = json.load(archivo)
        except FileNotFoundError:
            print(f"Archivo de rutas no encontrado: {archivo_json}")
            self.rutas = []
        except Exception as e:
            print(f"Error al cargar rutas: {e}")
            self.rutas = []
        
        # Pre-calcular modelo inferido para cada ruta
        self._indexar_modelos()
    
    def _indexar_modelos(self) -> None:
        """
        Pre-indexa los modelos inferidos para cada ruta.
        Esto mejora el rendimiento de las búsquedas.
        """
        self._indice_por_modelo: Dict[str, List[Dict[str, Any]]] = {}
        
        for ruta in self.rutas:
            modelo = self._inferir_modelo(ruta['controlador'])
            
            if modelo not in self._indice_por_modelo:
                self._indice_por_modelo[modelo] = []
            
            self._indice_por_modelo[modelo].append(ruta)
    
    def _inferir_modelo(self, controlador: str) -> str:
        """
        Infiere el nombre del modelo a partir del nombre del controlador.
        
        Algoritmo:
        1. Extrae la última parte del controlador (después del último /)
        2. Aplica reglas de singularización en español/inglés
        
        Args:
            controlador: Nombre del controlador (ej: "api/orders")
            
        Returns:
            Nombre del modelo inferido en singular (ej: "order")
            
        Ejemplos:
            - "api/users" → "user"
            - "admin/categories" → "category"
            - "v2/product_variants" → "product_variant"
            - "domain/order_items" → "order_item"
        """
        # Obtener la última parte del controlador
        partes = controlador.split('/')
        nombre = partes[-1]
        
        # Aplicar singularización
        return self._singularizar(nombre)
    
    def _singularizar(self, palabra: str) -> str:
        """
        Convierte una palabra plural a singular.
        
        Maneja casos comunes en inglés:
        - categories → category
        - users → user
        - addresses → address
        - statuses → status
        """
        # Caso: palabras terminadas en 'ies' (categories → category)
        if palabra.endswith('ies'):
            return palabra[:-3] + 'y'
        
        # Caso: palabras terminadas en 'ses', 'xes', 'zes', 'ches', 'shes'
        # (addresses → address, boxes → box, quizzes → quiz)
        if palabra.endswith(('sses', 'xes', 'zes', 'ches', 'shes')):
            return palabra[:-2]
        
        # Caso: palabras terminadas en 'es' pero no 'ss' + 'es'
        # (statuses → status, pero NOT classes → class)
        if palabra.endswith('es') and len(palabra) > 3:
            # Verificar si es un plural regular -es
            base = palabra[:-2]
            if base.endswith(('s', 'x', 'z', 'ch', 'sh')):
                return base
        
        # Caso: plural regular 's' (users → user)
        if palabra.endswith('s') and not palabra.endswith('ss'):
            return palabra[:-1]
        
        # Si no coincide con ningún patrón, devolver sin cambios
        return palabra
    
    def buscar_por_modelo_accion(
        self,
        modelo: str,
        accion: str
    ) -> List[Dict[str, Any]]:
        """
        Busca rutas que coincidan con el modelo y acción especificados.
        
        Infiere el modelo del controlador en tiempo de ejecución,
        NO depende de un campo 'acciones_modelo' en el JSON.
        
        Args:
            modelo: Nombre del modelo en singular (ej: "user", "order")
            accion: Acción del controlador (ej: "index", "show", "create")
            
        Returns:
            Lista de rutas que manejan ese modelo y acción
            
        Ejemplo:
            buscador = BuscadorControladorPorModelo("todo-list-api")
            resultados = buscador.buscar_por_modelo_accion("user", "index")
            # Encuentra: GET /api/users → api/users#index
        """
        modelo_lower = modelo.lower()
        accion_lower = accion.lower()
        
        resultados = []
        
        # Usar el índice pre-calculado
        rutas_modelo = self._indice_por_modelo.get(modelo_lower, [])
        
        for ruta in rutas_modelo:
            if ruta.get('accion', '').lower() == accion_lower:
                resultados.append(ruta)
        
        return resultados
    
    def buscar_por_modelo(self, modelo: str) -> List[Dict[str, Any]]:
        """
        Busca todas las rutas que manejan un modelo específico.
        
        Args:
            modelo: Nombre del modelo en singular
            
        Returns:
            Lista de rutas que manejan ese modelo (todas las acciones)
        """
        modelo_lower = modelo.lower()
        return self._indice_por_modelo.get(modelo_lower, [])
    
    def listar_modelos_disponibles(self) -> List[str]:
        """
        Lista todos los modelos inferidos de las rutas cargadas.
        
        Returns:
            Lista ordenada de nombres de modelos únicos
        """
        return sorted(self._indice_por_modelo.keys())
    
    def obtener_acciones_modelo(self, modelo: str) -> List[str]:
        """
        Lista todas las acciones disponibles para un modelo.
        
        Args:
            modelo: Nombre del modelo
            
        Returns:
            Lista de acciones únicas (ej: ["index", "show", "create"])
        """
        rutas = self.buscar_por_modelo(modelo)
        acciones = set(r.get('accion', '') for r in rutas)
        return sorted(acciones)


# =============================================================================
# EJECUCIÓN DE PRUEBA
# =============================================================================

if __name__ == "__main__":
    buscador = BuscadorControladorPorModelo("todo-list-api")
    
    print("Modelos disponibles:")
    for modelo in buscador.listar_modelos_disponibles()[:10]:
        acciones = buscador.obtener_acciones_modelo(modelo)
        print(f"  - {modelo}: {', '.join(acciones)}")
    
    print()
    modelo = input("Modelo a buscar: ").strip()
    accion = input("Acción a buscar: ").strip()
    
    resultados = buscador.buscar_por_modelo_accion(modelo, accion)
    
    print(f"\nRutas encontradas para {modelo}#{accion}:")
    for r in resultados:
        print(f"  {r['verbo']:6} {r['ruta']:50} -> {r['controlador']}#{r['accion']}")
```

---

## 7. Integración con LangGraph

### Agregar al archivo `agentes/analizador.py`

```python
# Importar las capacidades
from capacidades.lectura.lector_archivos import LectorArchivos
from capacidades.lectura.listador_archivos import ListadorArchivos
from capacidades.busqueda.buscador_repositorios import BuscadorRepositorios
from capacidades.busqueda.buscador_controladores_por_ruta import BuscadorControladorPorRuta
from capacidades.busqueda.buscador_controladores_por_modelo import BuscadorControladorPorModelo


# =============================================================================
# HERRAMIENTAS DE ANÁLISIS
# =============================================================================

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


# Actualizar lista de herramientas
herramientas = [
    obtener_fecha_actual,
    listar_repositorios,
    obtener_repositorio_por_endpoint,
    buscar_controlador_por_ruta,
    leer_archivo,
    buscar_controlador_por_modelo,
    obtener_detalle_repositorio,
    listar_archivos_repositorio,
]
```

---

## 8. Archivos `__init__.py`

### `capacidades/__init__.py`

```python
"""
Paquete de capacidades del agente TPM.
"""
```

### `capacidades/lectura/__init__.py`

```python
"""
Capacidades de lectura de archivos.
"""
from .lector_archivos import LectorArchivos
from .listador_archivos import ListadorArchivos

__all__ = ['LectorArchivos', 'ListadorArchivos']
```

### `capacidades/busqueda/__init__.py`

```python
"""
Capacidades de búsqueda en repositorios.
"""
from .buscador_repositorios import BuscadorRepositorios
from .buscador_controladores_por_ruta import BuscadorControladorPorRuta
from .buscador_controladores_por_modelo import BuscadorControladorPorModelo

__all__ = [
    'BuscadorRepositorios',
    'BuscadorControladorPorRuta',
    'BuscadorControladorPorModelo'
]
```

---

## 9. Criterios de Aceptación

- [x] `LectorArchivos` lee archivos correctamente usando `WORKSPACE_PATH`
- [x] `ListadorArchivos` lista archivos y directorios excluyendo carpetas configuradas
- [x] `BuscadorRepositorios` encuentra repositorios por endpoint
- [x] `BuscadorRepositorios` lista todos los repositorios configurados
- [x] `BuscadorControladorPorRuta` usa búsqueda jerárquica (exacta → prefijo → fuzzy)
- [x] `BuscadorControladorPorRuta` no confunde rutas similares (ej: `/api/users` vs `/api/user_groups`)
- [x] `BuscadorControladorPorModelo` infiere el modelo del controlador (NO depende de `acciones_modelo`)
- [x] `BuscadorControladorPorModelo` singulariza correctamente (users → user, categories → category)
- [x] Todas las clases están integradas como herramientas de LangGraph
- [x] Los archivos `__init__.py` exportan las clases correctamente
- [x] Herramienta `listar_repositorios()` agregada al agente
- [x] Archivo `datos/repositorios.json` configurado con repositorio de ejemplo

---

## 10. Estado de Implementación

**Fecha de completado**: Enero 22, 2026

### ✅ Archivos Implementados

**Capacidades de Lectura:**
- ✅ `capacidades/lectura/lector_archivos.py`
- ✅ `capacidades/lectura/listador_archivos.py`
- ✅ `capacidades/lectura/__init__.py`

**Capacidades de Búsqueda:**
- ✅ `capacidades/busqueda/buscador_repositorios.py`
- ✅ `capacidades/busqueda/buscador_controladores_por_ruta.py`
- ✅ `capacidades/busqueda/buscador_controladores_por_modelo.py`
- ✅ `capacidades/busqueda/__init__.py`

**Datos:**
- ✅ `datos/repositorios.json`

**Integración:**
- ✅ `agentes/analizador.py` - 8 herramientas integradas

### 📋 Herramientas Disponibles

1. `obtener_fecha_actual()` - Obtiene fecha/hora actual
2. `listar_repositorios()` - Lista todos los repositorios configurados ⭐ **NUEVA**
3. `obtener_repositorio_por_endpoint(url)` - Identifica repositorio por URL
4. `buscar_controlador_por_ruta(url, repositorio)` - Encuentra controlador por ruta
5. `leer_archivo(repositorio, ruta_relativa)` - Lee contenido de archivos
6. `buscar_controlador_por_modelo(modelo, accion, repositorio)` - Busca por modelo y acción
7. `obtener_detalle_repositorio(repositorio)` - Lee README.md
8. `listar_archivos_repositorio(repositorio)` - Lista todos los archivos

### 🎯 Características Destacadas

- **Búsqueda Jerárquica Inteligente**: Evita falsos positivos usando exacta → prefijo → fuzzy
- **Inferencia Automática de Modelos**: No depende del campo `acciones_modelo`
- **Singularización Correcta**: Maneja plurales en inglés (users → user, categories → category)
- **Sin Errores de Linter**: Todo el código pasa las validaciones
- **Reutilización de Código**: La herramienta `listar_repositorios()` reutiliza `BuscadorRepositorios`

### 📦 Repositorio de Ejemplo

Configurado en `datos/repositorios.json`:
- Nombre: `todo-list-api`
- Endpoint: `api.local`
- Ambiente: `local`
