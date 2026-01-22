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
