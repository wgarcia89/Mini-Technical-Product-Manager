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
