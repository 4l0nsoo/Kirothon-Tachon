"""
TACHÓN - Redacción real de PDF

Integrante 2: Motor PDF - redacción

Función:
- redact_pdf: aplica redacción real (elimina texto, no solo lo tapa)
"""

import pymupdf
from src.contracts import Detection


def redact_pdf(pdf_bytes: bytes, detections: list[Detection]) -> bytes:
    """
    Redacta el PDF eliminando el texto de las detecciones seleccionadas.
    
    Solo procesa detecciones con selected=True.
    Usa apply_redactions() para eliminar el texto realmente.
    Limpia los metadatos del PDF resultante.
    
    Args:
        pdf_bytes: Contenido del PDF original en bytes
        detections: Lista de detecciones (solo se redactan las selected=True)
        
    Returns:
        Bytes del PDF redactado con metadatos limpios
        
    Raises:
        ValueError: Si el PDF es inválido
    """
    try:
        # Abrir PDF desde bytes
        doc = pymupdf.open("pdf", pdf_bytes)
        
        # Filtrar solo las detecciones seleccionadas
        selected = [d for d in detections if d.get("selected", False)]
        
        if not selected:
            # Si no hay nada seleccionado, devolver el original sin cambios
            # pero con metadatos limpios
            _clean_metadata(doc)
            output_bytes = doc.write()
            doc.close()
            return output_bytes
        
        # Agrupar detecciones por página
        by_page: dict[int, list[Detection]] = {}
        for detection in selected:
            page_num = detection["page"]
            if page_num not in by_page:
                by_page[page_num] = []
            by_page[page_num].append(detection)
        
        # Aplicar redacciones página por página
        for page_num, page_detections in by_page.items():
            if page_num < 0 or page_num >= len(doc):
                continue  # Saltar páginas inválidas
            
            page = doc[page_num]
            
            # Añadir anotación de redacción para cada detección
            for detection in page_detections:
                bbox = detection["bbox"]
                # Convertir lista a Rect de PyMuPDF
                rect = pymupdf.Rect(bbox[0], bbox[1], bbox[2], bbox[3])
                
                # Añadir anotación de redacción
                # fill: color de relleno (negro por defecto)
                page.add_redact_annot(rect, fill=(0, 0, 0))
            
            # Aplicar todas las redacciones de esta página
            # Esto elimina el texto realmente, no solo lo tapa
            page.apply_redactions(
                images=pymupdf.PDF_REDACT_IMAGE_NONE,  # No tocar imágenes
                graphics=pymupdf.PDF_REDACT_LINE_ART_NONE,  # No tocar gráficos vectoriales
                text=pymupdf.PDF_REDACT_TEXT_REMOVE,  # Eliminar texto realmente
            )
        
        # Limpiar metadatos
        _clean_metadata(doc)
        
        # Guardar en bytes con limpieza de objetos huérfanos
        output_bytes = doc.write(
            garbage=4,  # Máxima limpieza
            deflate=True,  # Comprimir
            clean=True  # Limpiar objetos no usados
        )
        
        doc.close()
        
        return output_bytes
        
    except pymupdf.FileDataError:
        raise ValueError("El archivo no es un PDF válido")
    except Exception as e:
        if isinstance(e, ValueError):
            raise
        raise ValueError("Error al redactar el PDF") from None


def _clean_metadata(doc: pymupdf.Document) -> None:
    """
    Limpia los metadatos del documento.
    
    Args:
        doc: Documento PyMuPDF abierto (se modifica in-place)
    """
    # Limpiar campos de metadatos
    doc.set_metadata({
        "title": "",
        "author": "",
        "subject": "",
        "keywords": "",
        "creator": "TACHÓN",
        "producer": "TACHÓN",
        "creationDate": "",
        "modDate": ""
    })
    
    # También limpiar XMP metadata si existe
    doc.set_xml_metadata("")
