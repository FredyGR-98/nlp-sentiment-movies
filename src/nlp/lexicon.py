"""Diccionario lexico base para comentarios de capacitaciones."""

POSITIVOS = [
    {"pattern": "excelente", "peso": 2, "tema": "general"},
    {"pattern": "muy bueno", "peso": 2, "tema": "general"},
    {"pattern": "muy buena", "peso": 2, "tema": "general"},
    {"pattern": "muy clara", "peso": 2, "tema": "claridad"},
    {"pattern": "muy claro", "peso": 2, "tema": "claridad"},
    {"pattern": "bien explicado", "peso": 2, "tema": "relator"},
    {"pattern": "explico bien", "peso": 2, "tema": "relator"},
    {"pattern": "explicaba bien", "peso": 2, "tema": "relator"},
    {"pattern": "facil de entender", "peso": 2, "tema": "claridad"},
    {"pattern": "faciles de entender", "peso": 2, "tema": "claridad"},
    {"pattern": "util", "peso": 1, "tema": "general"},
    {"pattern": "interesante", "peso": 1, "tema": "contenido"},
    {"pattern": "dinamico", "peso": 1, "tema": "contenido"},
    {"pattern": "bien organizado", "peso": 2, "tema": "organizacion"},
    {"pattern": "buena capacitacion", "peso": 1, "tema": "general"},
    {"pattern": "fue buena", "peso": 1, "tema": "general"},
    {"pattern": "bastante buena", "peso": 1, "tema": "general"},
    {"pattern": "aprendi bastante", "peso": 2, "tema": "general"},
]

NEGATIVOS = [
    {"pattern": "falto practica", "peso": -2, "tema": "practica"},
    {"pattern": "falto mas practica", "peso": -2, "tema": "practica"},
    {"pattern": "muy largo", "peso": -1, "tema": "duracion"},
    {"pattern": "muy larga", "peso": -1, "tema": "duracion"},
    {"pattern": "demasiado largo", "peso": -2, "tema": "duracion"},
    {"pattern": "demasiado larga", "peso": -2, "tema": "duracion"},
    {"pattern": "poco claro", "peso": -2, "tema": "claridad"},
    {"pattern": "confuso", "peso": -2, "tema": "claridad"},
    {"pattern": "no se entendio", "peso": -2, "tema": "claridad"},
    {"pattern": "no explico bien", "peso": -2, "tema": "relator"},
    {"pattern": "aburrido", "peso": -1, "tema": "contenido"},
    {"pattern": "tedioso", "peso": -2, "tema": "contenido"},
    {"pattern": "repetitivo", "peso": -1, "tema": "contenido"},
    {"pattern": "muy repetitivo", "peso": -2, "tema": "contenido"},
    {"pattern": "se extendia demasiado", "peso": -1, "tema": "duracion"},
    {"pattern": "horario pesado", "peso": -1, "tema": "organizacion"},
    {"pattern": "horario fue pesado", "peso": -1, "tema": "organizacion"},
    {"pattern": "fue pesado", "peso": -1, "tema": "organizacion"},
    {"pattern": "faltaron mas ejemplos practicos", "peso": -2, "tema": "practica"},
    {"pattern": "poco util", "peso": -2, "tema": "general"},
    {"pattern": "no me gusto", "peso": -2, "tema": "general"},
    {"pattern": "mala capacitacion", "peso": -2, "tema": "general"},
]

CONECTORES = [
    {"pattern": "pero"},
    {"pattern": "sin embargo"},
    {"pattern": "aunque"},
    {"pattern": "no obstante"},
]
