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
