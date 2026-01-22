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
