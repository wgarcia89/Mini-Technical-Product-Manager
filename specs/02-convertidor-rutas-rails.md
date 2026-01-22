# SPEC-02: Convertidor de Rutas Rails

## Resumen

Esta especificación define la utilidad `ConvertidorRutasRails` para transformar la salida del comando `rails routes` en un archivo JSON estructurado que el agente puede consultar.

---

## 1. Propósito

El convertidor procesa la salida de texto del comando `bundle exec rails routes` y genera un archivo JSON con información estructurada sobre cada ruta, incluyendo:

- Verbo HTTP (GET, POST, PUT, PATCH, DELETE)
- Ruta URL
- Controlador
- Acción
- Ruta relativa del archivo del controlador

---

## 2. Formato de Entrada

La entrada es un archivo de texto con la salida de `bundle exec rails routes`:

```
                               Prefix Verb   URI Pattern                    Controller#Action
                           api_images GET    /api/images(.:format)          admin/images#index
                                      POST   /api/images(.:format)          admin/images#create
                      admin_campaigns GET    /admin/campaigns(.:format)     admin/campaigns#index
                                      POST   /admin/campaigns(.:format)     admin/campaigns#create
                       admin_campaign GET    /admin/campaigns/:id(.:format) admin/campaigns#show
                                      PATCH  /admin/campaigns/:id(.:format) admin/campaigns#update
                                      PUT    /admin/campaigns/:id(.:format) admin/campaigns#update
                                      DELETE /admin/campaigns/:id(.:format) admin/campaigns#destroy
```

---

## 3. Formato de Salida

El archivo JSON de salida tiene la siguiente estructura:

```json
[
  {
    "verbo": "GET",
    "ruta": "/api/images(.:format)",
    "controlador": "admin/images",
    "accion": "index",
    "ruta_archivo": "app/controllers/admin/images_controller.rb"
  },
  {
    "verbo": "POST",
    "ruta": "/api/images(.:format)",
    "controlador": "admin/images",
    "accion": "create",
    "ruta_archivo": "app/controllers/admin/images_controller.rb"
  }
]
```

---

## 4. Implementación

### Archivo `utilidades/convertidor_rutas_rails.py`

```python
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
```

---

## 5. Cómo Obtener las Rutas de un Proyecto Rails

### Paso 1: Generar el archivo de rutas

En el directorio del proyecto Rails, ejecutar:

```bash
bundle exec rails routes > rutas.txt
```

### Paso 2: Copiar el archivo al directorio de datos

```bash
cp rutas.txt /ruta/a/mini-tpm/datos/rutas/nombre-proyecto.txt
```

### Paso 3: Ejecutar el convertidor

```bash
cd mini-tpm
python utilidades/convertidor_rutas_rails.py datos/rutas/nombre-proyecto.txt datos/rutas/nombre-proyecto.json
```

---

## 6. Estructura de Datos de Salida

### Campos del JSON

| Campo | Tipo | Descripción | Ejemplo |
|-------|------|-------------|---------|
| `verbo` | string | Verbo HTTP | `"GET"`, `"POST"`, `"PUT"`, `"PATCH"`, `"DELETE"` |
| `ruta` | string | Patrón de la URL | `"/admin/campaigns/:id(.:format)"` |
| `controlador` | string | Nombre del controlador | `"admin/campaigns"` |
| `accion` | string | Acción del controlador | `"index"`, `"show"`, `"create"`, `"update"`, `"destroy"` |
| `ruta_archivo` | string | Ruta relativa al archivo | `"app/controllers/admin/campaigns_controller.rb"` |

---

## 7. Ejemplo Completo

### Entrada (`datos/rutas/mi-api.txt`)

```
                               Prefix Verb   URI Pattern                         Controller#Action
                         api_usuarios GET    /api/usuarios(.:format)             api/usuarios#index
                                      POST   /api/usuarios(.:format)             api/usuarios#create
                          api_usuario GET    /api/usuarios/:id(.:format)         api/usuarios#show
                                      PATCH  /api/usuarios/:id(.:format)         api/usuarios#update
                                      DELETE /api/usuarios/:id(.:format)         api/usuarios#destroy
```

### Salida (`datos/rutas/mi-api.json`)

```json
[
  {
    "verbo": "GET",
    "ruta": "/api/usuarios(.:format)",
    "controlador": "api/usuarios",
    "accion": "index",
    "ruta_archivo": "app/controllers/api/usuarios_controller.rb"
  },
  {
    "verbo": "POST",
    "ruta": "/api/usuarios(.:format)",
    "controlador": "api/usuarios",
    "accion": "create",
    "ruta_archivo": "app/controllers/api/usuarios_controller.rb"
  },
  {
    "verbo": "GET",
    "ruta": "/api/usuarios/:id(.:format)",
    "controlador": "api/usuarios",
    "accion": "show",
    "ruta_archivo": "app/controllers/api/usuarios_controller.rb"
  },
  {
    "verbo": "PATCH",
    "ruta": "/api/usuarios/:id(.:format)",
    "controlador": "api/usuarios",
    "accion": "update",
    "ruta_archivo": "app/controllers/api/usuarios_controller.rb"
  },
  {
    "verbo": "DELETE",
    "ruta": "/api/usuarios/:id(.:format)",
    "controlador": "api/usuarios",
    "accion": "destroy",
    "ruta_archivo": "app/controllers/api/usuarios_controller.rb"
  }
]
```

---

## 8. Criterios de Aceptación

- [ ] La clase `ConvertidorRutasRails` existe en `utilidades/convertidor_rutas_rails.py`
- [ ] El método `extraer_rutas()` parsea correctamente la salida de `rails routes`
- [ ] El método `guardar_json()` genera JSON válido y formateado
- [ ] El método `procesar()` ejecuta el flujo completo
- [ ] Se puede ejecutar desde línea de comandos
- [ ] Soporta procesamiento de directorios completos
- [ ] Los campos del JSON usan nombres en español
