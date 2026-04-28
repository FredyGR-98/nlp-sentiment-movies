# OCR y Analisis de Evaluaciones de Capacitacion

![Python](https://img.shields.io/badge/Python-3.x-3776AB?style=flat-square&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)
![OCR](https://img.shields.io/badge/OCR-Tesseract-5A5A5A?style=flat-square)
![Excel](https://img.shields.io/badge/Salida-Excel-217346?style=flat-square&logo=microsoft-excel&logoColor=white)

Proyecto para procesar formularios escaneados de evaluacion de capacitaciones, extraer datos estructurados y generar un Excel listo para analisis.

La solucion combina OCR, limpieza de texto, parsing de secciones, lectura de tabla de evaluacion y una capa ligera de NLP para transformar documentos fisicos en resultados utilizables.

## Problema que resuelve

En muchas organizaciones, las evaluaciones de capacitacion siguen llegando como PDFs o imagenes escaneadas. Eso vuelve lento:

- revisar resultados manualmente;
- consolidar puntajes;
- interpretar comentarios abiertos;
- generar trazabilidad por documento.

El objetivo de este proyecto es reducir ese trabajo operativo y convertir cada formulario en registros estructurados listos para analisis.

## Solucion implementada

El flujo actual del sistema es:

```text
documento -> OCR -> limpieza OCR -> parser -> scoring -> Excel
```

Cada documento se trata como una capacitacion independiente. Si el formulario no contiene todos los campos esperados, el sistema genera un `capacitacion_id` usando `fecha + relator + archivo`, con respaldo en el nombre del documento cuando falta informacion.

## Que entrega el proyecto

La salida principal es un archivo Excel con tres hojas:

| Hoja | Contenido |
|---|---|
| `CAPACITACIONES` | Una fila por documento, con identificacion, metadata y score final |
| `RELATOR_EVALUACION` | Una fila por item evaluado dentro de la tabla |
| `COMENTARIOS` | Una fila por comentario procesado, con sentimiento, insight y temas |

### Campos principales por hoja

**CAPACITACIONES**

- `capacitacion_id`
- `documento_origen`
- `nombre_evento`
- `fecha`
- `relator`
- `score_eval`
- `score_nlp`
- `score_nlp_escala`
- `score_final`
- `nivel`

**RELATOR_EVALUACION**

- `capacitacion_id`
- `item`
- `valor_numerico`
- `valor_texto`

**COMENTARIOS**

- `capacitacion_id`
- `comentario`
- `sentimiento`
- `score_comentario`
- `score_comentario_escala`
- `insight`
- `temas`

## Logica de negocio actual

### Extraccion del formulario

El parser busca principalmente:

- `nombre_evento`
- `fecha`
- `relator`
- `comentario`
- filas de la tabla de evaluacion

### Analisis NLP

El analisis NLP se aplica solo sobre comentarios y usa un enfoque lexico-reglado, no un modelo pesado. Expone:

- `score_nlp` en escala `0-100`
- `score_nlp_escala` en escala `0-5`
- `tipo`: `positivo | negativo | mixto`
- `insight`
- `temas`

### Score final

La formula actual del score es:

- `score_eval = promedio(valor_numerico) * 20`
- `score_nlp = score del comentario en escala 0-100`
- `score_final = (score_eval * 0.7) + (score_nlp * 0.3)`
- `nivel = BAJO | MEDIO | ALTO`

## Dashboard Streamlit

La app web vive en `app.py` y reutiliza el pipeline actual sin duplicar logica.

Incluye tres secciones principales:

- `Contexto`: explica el problema y el flujo del sistema.
- `NLP`: muestra el razonamiento del analizador de comentarios.
- `Ejecucion`: permite subir archivos, procesarlos y revisar resultados.

Actualmente permite:

- cargar multiples PDFs o imagenes;
- ejecutar procesamiento por lote;
- revisar metricas principales y metricas de calidad;
- visualizar las tres hojas generadas;
- descargar el Excel final.

## Arquitectura resumida

```text
app.py
  -> src/main.py
     -> OCR
     -> limpieza OCR
     -> parser de secciones
     -> parser de tabla
     -> scoring final
     -> exportacion Excel
```

## Estructura del repositorio

```text
.
|-- app.py
|-- src/
|   |-- config.py
|   |-- main.py
|   |-- domain/
|   |-- etl/
|   |-- nlp/
|   |-- parser/
|   `-- scoring/
|-- data/
|   |-- input/
|   |-- output/
|   `-- processed/
|-- tools/
|   `-- poppler/
|-- logs/
|-- test_document.py
|-- test_pipeline.py
|-- setup.bat
|-- run.bat
|-- test.bat
|-- test_document.bat
|-- requirements.txt
`-- README.md
```

## Requisitos

- Python 3.x
- Tesseract OCR instalado o disponible en la ruta configurada
- Poppler para conversion de PDF a imagen si se procesan PDFs

Dependencias principales:

- `pandas`
- `openpyxl`
- `pytesseract`
- `Pillow`
- `pdf2image`
- `pypdf`
- `streamlit`

## Configuracion

El proyecto usa `.env` para rutas y parametros basicos. Puedes partir desde `.env.example`.

Variables relevantes:

- `INPUT_PDF_PATH`
- `OUTPUT_RESULTS_PATH`
- `PROCESSED_DATA_PATH`
- `TESSERACT_PATH`
- `POPPLER_PATH`
- `OCR_LANGUAGE`
- `LOG_LEVEL`
- `LOG_FILE`

Nota:

- para formularios en espanol, normalmente conviene usar `OCR_LANGUAGE=spa`;
- si procesas PDFs y falla la conversion, `POPPLER_PATH` puede apuntar a `tools/poppler`.

## Ejecucion local

### 1. Setup rapido en Windows

```powershell
setup.bat
```

### 2. Instalacion manual

```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

## Formas de uso

### Ejecutar procesamiento por lote

Coloca archivos en `data/input/` y ejecuta:

```powershell
run.bat
```

O directamente:

```powershell
venv\Scripts\python src/main.py
```

La salida se guarda en `data/output/`.

### Levantar el dashboard

```powershell
venv\Scripts\streamlit run app.py
```

### Probar un documento puntual

```powershell
venv\Scripts\python test_document.py "C:\ruta\archivo.pdf" --lang spa
```

O de forma interactiva:

```powershell
test_document.bat
```

Ese flujo:

- procesa un solo documento;
- muestra OCR crudo y OCR limpio;
- muestra las filas generadas en cada hoja;
- exporta un Excel de prueba.

### Smoke test rapido

```powershell
test.bat
```

## Limitaciones actuales

- El parser esta orientado al formato de formulario actual; cambios grandes en layout pueden afectar la extraccion.
- El NLP es intencionalmente simple y reglado; sirve para interpretacion ligera, no para semantica profunda.
- El proyecto funciona mejor con OCR configurado para el idioma correcto del formulario.
- El dashboard y los scripts actuales estan pensados principalmente para uso local en Windows.

## Estado del proyecto

Hoy el proyecto ya es funcional para procesamiento y revision de resultados. La siguiente mejora natural es seguir ordenando el codigo, fortalecer la documentacion visual del dashboard y continuar refinando la extraccion para formularios reales.
