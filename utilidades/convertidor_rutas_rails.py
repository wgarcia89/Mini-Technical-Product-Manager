"""
Módulo para convertir la salida de `rails routes` a JSON estructurado.
"""

import re
import json
from typing import List, Dict, Optional


class ConvertidorRutasRails:
    """
    Convierte la salida del comando `rails routes` en un archivo JSON estructurado.
    
    Ejemplo de uso:
        convertidor = ConvertidorRutasRails()
        convertidor.procesar("datos/rutas/mi-proyecto.txt", "datos/rutas/mi-proyecto.json")
    """
    
    def __init__(self):
        """Inicializa el convertidor con el patrón regex para extraer rutas."""
        # Patrón para capturar: VERBO, RUTA, CONTROLADOR, ACCION
        self.patron_ruta = re.compile(
            r"(GET|POST|PATCH|PUT|DELETE)\s+(\S+)\s+(\S+?)#(\S+)",
            re.IGNORECASE
        )
    
    def extraer_rutas(self, archivo_entrada: str) -> List[Dict[str, str]]:
        """
        Extrae las rutas desde un archivo de texto.
        
        Args:
            archivo_entrada: Ruta al archivo de texto con la salida de `rails routes`
            
        Returns:
            Lista de diccionarios con la información de cada ruta
        """
        rutas = []
        
        with open(archivo_entrada, 'r', encoding='utf-8') as archivo:
            for linea in archivo:
                coincidencia = self.patron_ruta.search(linea)
                if coincidencia:
                    verbo, ruta, controlador, accion = coincidencia.groups()
                    rutas.append({
                        "verbo": verbo.upper(),
                        "ruta": ruta,
                        "controlador": controlador,
                        "accion": accion,
                        "ruta_archivo": self._generar_ruta_archivo(controlador)
                    })
        
        return rutas
    
    def _generar_ruta_archivo(self, controlador: str) -> str:
        """
        Genera la ruta relativa del archivo del controlador.
        
        Args:
            controlador: Nombre del controlador (ej: "admin/images")
            
        Returns:
            Ruta relativa del archivo (ej: "app/controllers/admin/images_controller.rb")
        """
        return f"app/controllers/{controlador}_controller.rb"
    
    def guardar_json(self, rutas: List[Dict[str, str]], archivo_salida: str) -> None:
        """
        Guarda las rutas en un archivo JSON.
        
        Args:
            rutas: Lista de diccionarios con la información de las rutas
            archivo_salida: Ruta donde guardar el archivo JSON
        """
        with open(archivo_salida, 'w', encoding='utf-8') as archivo:
            json.dump(rutas, archivo, ensure_ascii=False, indent=2)
    
    def procesar(self, archivo_entrada: str, archivo_salida: str) -> int:
        """
        Procesa el archivo de entrada y genera el archivo JSON de salida.
        
        Args:
            archivo_entrada: Ruta al archivo de texto con las rutas
            archivo_salida: Ruta donde guardar el archivo JSON
            
        Returns:
            Número de rutas extraídas
        """
        rutas = self.extraer_rutas(archivo_entrada)
        self.guardar_json(rutas, archivo_salida)
        print(f"✓ {len(rutas)} rutas extraídas y guardadas en {archivo_salida}")
        return len(rutas)
    
    def procesar_directorio(self, directorio_entrada: str, directorio_salida: str) -> Dict[str, int]:
        """
        Procesa todos los archivos .txt de un directorio.
        
        Args:
            directorio_entrada: Directorio con archivos .txt
            directorio_salida: Directorio donde guardar los archivos .json
            
        Returns:
            Diccionario con el conteo de rutas por archivo
        """
        import os
        
        resultados = {}
        
        for nombre_archivo in os.listdir(directorio_entrada):
            if nombre_archivo.endswith('.txt'):
                entrada = os.path.join(directorio_entrada, nombre_archivo)
                salida = os.path.join(
                    directorio_salida, 
                    nombre_archivo.replace('.txt', '.json')
                )
                resultados[nombre_archivo] = self.procesar(entrada, salida)
        
        return resultados


# =============================================================================
# EJECUCIÓN DIRECTA
# =============================================================================

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 3:
        print("Uso: python convertidor_rutas_rails.py <entrada.txt> <salida.json>")
        print("  o: python convertidor_rutas_rails.py --directorio <dir_entrada> <dir_salida>")
        sys.exit(1)
    
    convertidor = ConvertidorRutasRails()
    
    if sys.argv[1] == "--directorio":
        if len(sys.argv) < 4:
            print("Error: Debe especificar directorio de entrada y salida")
            sys.exit(1)
        resultados = convertidor.procesar_directorio(sys.argv[2], sys.argv[3])
        print(f"\nResumen: {len(resultados)} archivos procesados")
        for archivo, conteo in resultados.items():
            print(f"  - {archivo}: {conteo} rutas")
    else:
        convertidor.procesar(sys.argv[1], sys.argv[2])
