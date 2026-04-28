"""
TRANSFORM - Limpieza y normalización de texto
Responsable de limpiar, validar y normalizar texto extraído.
"""

import logging
import re
import unicodedata

logger = logging.getLogger(__name__)


class TextTransformer:
    """Limpia y normaliza texto extraído del OCR."""
    
    def __init__(self):
        """Inicializar transformer."""
        self.regex_patterns = {
            "urls": r'https?://\S+',
            "emails": r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
            "phone": r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b',
            "multiple_spaces": r'\s+',
            "punctuation_spaces": r'\s+([.,!?;:])',
        }
    
    def clean_text(self, text: str, remove_urls: bool = True) -> str:
        """
        Pipeline completo de limpieza.
        
        Pasos:
        1. Normalizar Unicode
        2. Remover URLs y emails (opcional)
        3. Remover caracteres especiales OCR
        4. Normalizar espacios
        5. Convertir a minúsculas
        6. Remover acentos (opcional)
        
        Args:
            text: Texto a limpiar
            remove_urls: Si True, remover URLs/emails
        
        Returns:
            str: Texto limpio
        """
        if not text:
            return ""
        
        # 1. Normalizar Unicode
        text = self._normalize_unicode(text)
        
        # 2. Remover URLs y emails
        if remove_urls:
            text = self._remove_patterns(text, ["urls", "emails"])
        
        # 3. Remover caracteres especiales de OCR (líneas, símbolos raros)
        text = self._remove_ocr_artifacts(text)
        
        # 4. Normalizar espacios
        text = re.sub(self.regex_patterns["multiple_spaces"], " ", text)
        text = re.sub(self.regex_patterns["punctuation_spaces"], r"\1", text)
        
        # 5. Convertir a minúsculas
        text = text.lower()
        
        # 6. Remover espacios al inicio/final
        text = text.strip()
        
        return text
    
    def _normalize_unicode(self, text: str) -> str:
        """
        Normalizar caracteres Unicode.
        Útil para OCR que puede introducir caracteres raros.
        """
        return unicodedata.normalize("NFKD", text)
    
    def _remove_patterns(self, text: str, patterns: list) -> str:
        """Remover patrones específicos."""
        for pattern_name in patterns:
            if pattern_name in self.regex_patterns:
                text = re.sub(self.regex_patterns[pattern_name], "", text)
        return text
    
    def _remove_ocr_artifacts(self, text: str) -> str:
        """
        Remover artefactos comunes del OCR.
        Ejemplos:
        - Caracteres raros como |l| (uno, l, pipa confundidos)
        - Líneas horizontales (---, ===)
        - Caracteres de control
        """
        # Remover líneas horizontales
        text = re.sub(r'[-=_]{3,}', '', text)
        
        # Remover caracteres de control
        text = ''.join(char for char in text if not unicodedata.category(char).startswith('C'))
        
        # Remover caracteres raros (solo mantener alfanuméricos, puntuación básica, acentos)
        # Patrón: letras, números, puntuación común, acentos
        text = re.sub(r'[^\w\s.,!?\'"áéíóúñàèìòùäëïöüâêîôû\-()]', '', text, flags=re.UNICODE)
        
        return text
    
    def remove_accents(self, text: str) -> str:
        """
        Remover acentos de texto.
        
        Ejemplo: "México" → "Mexico"
        """
        nfd = unicodedata.normalize("NFD", text)
        return ''.join(char for char in nfd if unicodedata.category(char) != "Mn")
    
    def tokenize_sentences(self, text: str) -> list:
        """
        Dividir texto en oraciones.
        
        Args:
            text: Texto a dividir
        
        Returns:
            list: Lista de oraciones
        """
        # Dividir por puntos, signos de exclamación, interrogación
        sentences = re.split(r'[.!?]+', text)
        # Limpiar espacios y remover vacías
        sentences = [s.strip() for s in sentences if s.strip()]
        return sentences
    
    def get_statistics(self, text: str) -> dict:
        """
        Obtener estadísticas del texto.
        
        Returns:
            dict: Estadísticas de caracteres, palabras, oraciones
        """
        sentences = self.tokenize_sentences(text)
        words = text.split()
        
        return {
            "num_caracteres": len(text),
            "num_palabras": len(words),
            "num_oraciones": len(sentences),
            "promedio_palabras_por_oracion": len(words) / len(sentences) if sentences else 0,
            "promedio_caracteres_por_palabra": len(text) / len(words) if words else 0,
        }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    transformer = TextTransformer()
    
    # Test
    test_text = """
    El curso estuvo MUY BUENO!!
    Visitá https://ejemplo.com para más info.
    Contacta: contacto@ejemplo.com
    """
    
    cleaned = transformer.clean_text(test_text)
    print(f"Original: {test_text}")
    print(f"Limpio: {cleaned}")
    print(f"Estadísticas: {transformer.get_statistics(cleaned)}")
