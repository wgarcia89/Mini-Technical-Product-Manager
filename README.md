# Mini-TPM - Technical Product Manager Agent

Agente inteligente construido con LangGraph para análisis de proyectos Ruby on Rails.

## Instalación

1. Crear entorno virtual:
   ```bash
   python -m venv venv
   source venv/bin/activate
   ```

2. Instalar dependencias:
   ```bash
   pip install -r requirements.txt
   ```

3. Configurar variables de entorno:
   ```bash
   cp .env.example .env
   # Editar .env con tus valores
   ```

## Ejecución

```bash
pip install -U "langgraph-cli[inmem]"
langgraph dev
```

El servidor estará disponible en `http://localhost:8123`

## Proyecto de ejemplo (workspace)

Este repo incluye un proyecto de ejemplo generado con **Claude Code** en `mini-technical-product-manager-para-ruby/proyecto-ejemplo`.

Actualmente el ejemplo está empaquetado como `.zip`:

```bash
cd mini-technical-product-manager-para-ruby/proyecto-ejemplo
unzip -o todo-list-api.zip
```

Luego puedes configurar `WORKSPACE_PATH` para que apunte a esa carpeta (o a la carpeta que se genere al descomprimir el zip).

## Datos versionados (solo ejemplo)

La carpeta `mini-technical-product-manager-para-ruby/datos/` contiene **datos de ejemplo** (por ejemplo `repositorios.json` y archivos en `datos/rutas/`).

Aunque estén **versionados** en el repo, su objetivo es únicamente facilitar el arranque y las demos. En un uso real, reemplázalos por tus propios datos/definiciones.

## Variables de Entorno

| Variable | Descripción |
|----------|-------------|
| `GEMINI_API_KEY` | API key de Google Gemini |
| `WORKSPACE_PATH` | Ruta a los proyectos de software (puedes usar `mini-technical-product-manager-para-ruby/proyecto-ejemplo`) |
