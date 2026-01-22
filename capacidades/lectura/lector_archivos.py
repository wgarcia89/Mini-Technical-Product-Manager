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
