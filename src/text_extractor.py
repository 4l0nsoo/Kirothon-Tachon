"""
TACHÓN - Extracción de texto de PDF

Integrante 2: Motor PDF - extracción y localización

Funciones:
- extract_text: extrae texto por página
- locate_value: encuentra coordenadas de un valor en una página
"""

import pymupdf
from src.contracts import PageText


def extract_text(pdf_bytes: bytes) -> list[PageText]:
    """
    Extrae el texto de cada página del PDF.
    
    Args:
        pdf_bytes: Contenido del PDF en bytes
        
    Returns:
        Lista de diccionarios con página y texto
        
    Raises:
        ValueError: Si el PDF es inválido, está cifrado o no tiene texto
    """
    try:
        # Abrir PDF desde bytes
        doc = pymupdf.open("pdf", pdf_bytes)
        
        # Verificar si está cifrado
        if doc.is_encrypted:
            doc.close()
            raise ValueError("El PDF está cifrado y no se puede procesar")
        
        # Extraer texto de cada página
        pages_text: list[PageText] = []
        has_text = False
        
        for page_num in range(len(doc)):
            page = doc[page_num]
            text = page.get_text()
            
            if text.strip():
                has_text = True
            
            pages_text.append({
                "page": page_num,
                "text": text
            })
        
        doc.close()
        
        # Verificar que al menos una página tenga texto
        if not has_text:
            raise ValueError("El PDF no contiene texto extraíble")
        
        return pages_text
        
    except pymupdf.FileDataError:
        raise ValueError("El archivo no es un PDF válido")
    except Exception as e:
        if isinstance(e, ValueError):
            raise
        raise ValueError(f"Error al procesar el PDF: {str(e)}")


def locate_value(pdf_bytes: bytes, page: int, value: str) -> list[list[float]]:
    """
    Localiza todas las apariciones de un valor en una página.
    
    Args:
        pdf_bytes: Contenido del PDF en bytes
        page: Número de página (desde 0)
        value: Texto a buscar
        
    Returns:
        Lista de bboxes [x0, y0, x1, y1] donde aparece el valor
        
    Raises:
        ValueError: Si el PDF es inválido o la página no existe
    """
    try:
        # Abrir PDF desde bytes
        doc = pymupdf.open("pdf", pdf_bytes)
        
        # Verificar que la página existe
        if page < 0 or page >= len(doc):
            doc.close()
            raise ValueError(f"La página {page} no existe en el documento")
        
        # Buscar el valor en la página
        page_obj = doc[page]
        bboxes: list[list[float]] = []
        
        # search_for devuelve una lista de Rect (rectángulos)
        # Cada Rect es una tupla (x0, y0, x1, y1)
        rects = page_obj.search_for(value)
        
        for rect in rects:
            # Convertir Rect a lista [x0, y0, x1, y1]
            bbox = [rect.x0, rect.y0, rect.x1, rect.y1]
            bboxes.append(bbox)
        
        doc.close()
        
        return bboxes
        
    except pymupdf.FileDataError:
        raise ValueError("El archivo no es un PDF válido")
    except Exception as e:
        if isinstance(e, ValueError):
            raise
        raise ValueError(f"Error al buscar en el PDF: {str(e)}")
