---
inclusion: always
---

# TACHÓN — Steering Técnico

## Stack tecnológico

| Componente | Elección | Versión mínima |
|------------|----------|----------------|
| Lenguaje | Python | 3.11+ |
| Interfaz | Streamlit | - |
| PDF | PyMuPDF | - |
| Tests | pytest | - |
| Servicios externos | **Ninguno** | - |

## Estructura de carpetas

```
.
├── app.py                      # Punto de entrada Streamlit
├── src/
│   ├── contracts.py           # Tipos y contratos (fuente de verdad)
│   ├── text_extractor.py      # Integrante 2
│   ├── redactor.py            # Integrante 2
│   ├── pii_detector.py        # Integrante 3
│   ├── validators.py          # Integrante 3
│   ├── verifier.py            # Integrante 3
│   └── report_generator.py    # Integrante 1
├── tests/                      # Integrante 3
├── scripts/
│   └── generate_test_pdfs.py  # Integrante 3
├── examples/                   # PDFs sintéticos
├── .kiro/
│   ├── steering/              # Este archivo
│   ├── specs/                 # Specs con requirements, design, tasks
│   └── hooks/                 # Hook de pytest
├── .streamlit/
│   └── config.toml            # browser.gatherUsageStats = false
├── requirements.txt
└── README.md
```

## Contrato técnico

**Fuente de verdad:** `src/contracts.py`

Todas las funciones reciben y devuelven **bytes en memoria**: no se escriben archivos temporales con contenido del documento.

Las coordenadas son las de PyMuPDF: origen arriba a la izquierda, unidad en puntos, formato `[x0, y0, x1, y1]`. Páginas desde 0.

Ver `src/contracts.py` para los tipos `Detection` y `VerificationResult`.

**Regla:** el contrato solo se cambia con acuerdo de los tres integrantes y aviso en el chat del equipo.

## Principios de código

1. **Funciones puras y pequeñas:** cada función hace una cosa y la hace bien
2. **Type hints obligatorios:** todas las firmas de función deben estar tipadas
3. **Bytes en memoria:** no escribir archivos temporales con contenido del documento
4. **Sin dependencias nuevas sin acuerdo:** el stack está congelado; cualquier adición debe ser aprobada por los tres
5. **Errores controlados:** los módulos lanzan `ValueError` con mensaje en español y sin contenido del documento (PDF inválido, cifrado, sin texto)
6. **Independencia del verificador:** `verifier.py` abre el PDF resultante con código propio y no reutiliza nada de `redactor.py`. Así la verificación no se califica a sí misma

## Ejecución y pruebas

### Instalar dependencias

```bash
pip install -r requirements.txt
```

### Ejecutar la aplicación

```bash
streamlit run app.py
```

### Ejecutar pruebas

```bash
pytest -q
```

## Redacción real con PyMuPDF

**Nota técnica para el diseño:** usar anotaciones de redacción con `apply_redactions()` de PyMuPDF, limpiar metadatos y guardar con limpieza de objetos huérfanos.

**Verificar los nombres exactos en la documentación de su versión** y confirmar con un test que el texto bajo la caja ya no se extrae.

Pasos:

1. Abrir el PDF con `pymupdf.open("pdf", pdf_bytes)`
2. Para cada detección seleccionada, añadir anotación de redacción con `page.add_redact_annot(bbox)`
3. Aplicar las redacciones con `page.apply_redactions()`
4. Limpiar metadatos
5. Guardar en bytes con limpieza de objetos huérfanos
6. **Verificar:** extraer texto del resultado y exigir cero coincidencias

## Gestión de dependencias

- El Integrante 2 entrega primero `extract_text` y `locate_value` (meta: en main a las 15:30)
- Mientras tanto, el Integrante 3 trabaja con validadores y regex sobre texto plano
- El Integrante 1 trabaja con datos de ejemplo (stubs) hasta que los módulos reales estén disponibles

## Propiedad de archivos

**Regla:** cada archivo tiene un solo dueño. Nadie edita archivos ajenos sin avisar.

Ver sección 4 del plan para la tabla completa de responsabilidades.

## Integración

El Integrante 1 revisa que `app.py` llame a los módulos exactamente como define `src/contracts.py`. Lista incompatibilidades antes de modificar nada y propone el cambio mínimo.

## Pruebas obligatorias

Ver sección 12 del plan para la lista completa de tests obligatorios.

**Test crítico:** `test_redaccion_elimina_el_texto` debe demostrar que **el texto seleccionado ya no se extrae del resultado**.
