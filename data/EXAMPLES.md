# Datos de ejemplo

Este archivo deja ejemplos simples para probar la base actual del proyecto.

## Estructura esperada del formulario

El objetivo del proyecto es leer formularios de capacitacion que, idealmente, tengan tres bloques:

1. Encabezado
2. Tabla de evaluacion
3. Comentarios u observaciones

## Ejemplos de comentarios para pruebas NLP

Positivos:
- "Excelente capacitacion, aprendi bastante y el relator fue muy claro."
- "Buena actividad, contenido util y bien explicado."

Negativos:
- "Fue larga, poco practica y el horario no ayudo."
- "La organizacion fue mala y el contenido estuvo flojo."

Neutros:
- "La capacitacion se realizo en la tarde."
- "Se presento el material del curso."

## Salida base actual

La salida actual del pipeline sigue siendo simple y por pagina:

```csv
id,fecha,documento_nombre,comentario_original,comentario_limpio,sentimiento,score_numerico
demo_1,,demo.pdf,Excelente curso,excelente curso,positive,8.0
```

## Nota

La siguiente etapa del proyecto es reemplazar esta salida por registros estructurados del formulario:
- evento
- fecha
- relator
- comentario
- score
