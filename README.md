# Dashboard de calidad Campus360 (Python + Streamlit)

Datos originales en `data/` (CSV, sin modificar). Los cálculos están en `metricas.py` y la interfaz en `app.py`.

## Cómo ejecutarlo en Visual Studio Code
1. Abra esta carpeta en VS Code (Archivo > Abrir carpeta).
2. Terminal: `python -m venv .venv` y active el entorno (`.venv\Scripts\activate` en Windows).
3. `pip install -r requirements.txt`
4. `streamlit run app.py` (se abre en http://localhost:8501).

En la barra lateral elija iteración y módulo. Pestañas: Resumen, Gráficos, Matriz y ranking, Decisión.
