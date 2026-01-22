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

## Variables de Entorno

| Variable | Descripción |
|----------|-------------|
| `GEMINI_API_KEY` | API key de Google Gemini |
| `WORKSPACE_PATH` | Ruta a los proyectos de software |
