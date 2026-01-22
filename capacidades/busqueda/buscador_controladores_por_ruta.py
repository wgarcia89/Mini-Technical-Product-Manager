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
