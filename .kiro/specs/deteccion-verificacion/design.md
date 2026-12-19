# Diseño: detección y verificación

## Flujo de `detect_pii`

1. `extract_text(pdf_bytes)` devuelve el texto por página.
2. Por cada página, `find_candidates(text)` busca candidatos con regex y los valida (Luhn, DV del NIT).
3. Se resuelven los solapamientos por posición en el texto.
4. Los valores únicos de cada página se ubican con `locate_value(pdf_bytes, page, value)`.
5. Cada bbox recibe el tipo de su propia aparición: la k-ésima aparición del valor en el texto corresponde al k-ésimo bbox y toma el candidato que empieza en ella. Una aparición sin candidato propio (otra línea sin contexto, o dentro de otro dato) hereda el candidato de mayor rango, para reportar el valor en todas partes. Si el número de apariciones no coincide con el de bboxes, todos usan el de mayor rango.
6. Se descartan los bboxes contenidos en el de un tipo de mayor rango (CARD, NIT, EMAIL, ID_CO, PHONE_CO), los contenidos en un bbox mayor del mismo tipo (por ejemplo `300 000 0001` dentro de `+57 300 000 0001`) y los duplicados exactos.
7. Se ordena por página, `y0` y `x0`, y se asigna `p{page}-{type}-{n}` con `n` contado por página y tipo.

## Reglas de solapamiento

Prioridad: CARD, NIT, EMAIL, PHONE_CO, ID_CO. Se procesa en ese orden y un candidato se descarta si se cruza con uno ya aceptado.

Excepción para cumplir la regla A6 de `requirements.md`: los candidatos de ID_CO con contexto explícito reservan su número frente a PHONE_CO. Así `CC 3001234567` se reporta como ID_CO. Un ID_CO que se cruza con CARD, NIT o EMAIL se descarta antes de reservar nada.

## Verificador (`verify_redaction`)

- Abre el original y el resultado con `pymupdf` propio. No importa `redactor.py` ni `text_extractor.py` (lo comprueba una prueba con `ast`).
- `checked`: por cada detección seleccionada, `found_in_output` indica si su valor sigue en el texto extraíble del resultado. Normaliza texto y valor antes de comparar (R5): minúsculas y sin espacios, saltos de línea ni guiones (incluidos el guion de corte y el guion suave). Para PHONE_CO, CARD, ID_CO y NIT compara solo dígitos. Así detecta un valor que el resultado conserva partido en varias líneas o con otros separadores. Antes de esta regla, un correo partido por un salto de línea se daba por eliminado (falso aprobado).
- Si el mismo valor pertenece también a una detección no seleccionada, solo se revisa la zona (bbox) de la detección seleccionada. Si no, se revisa todo el documento.
- `control`: cuenta las detecciones no seleccionadas cuyo valor sigue presente. Se excluyen las que se confunden con un valor seleccionado (uno contenido en el otro, no iguales). Si el control falla, el resultado no pasa: indica que se borró de más o que el verificador no está leyendo texto.
- `metadata`: `fields_with_values` lista los campos con valor, salvo creator y producer vacíos o «TACHÓN», más `xmp` si hay XMP.
- `passed`: nada seleccionado queda, el control está completo y los metadatos están limpios.
- Errores `ValueError` sin contenido: PDF inválido, cifrado, o resultado idéntico al original cuando hay selecciones.
- `scope` es la constante `SCOPE`: declara que se comprobó texto extraíble y metadatos, y que no se comprobaron imágenes, adjuntos, anotaciones, capas ni PDFs escaneados.

## Módulos

| Módulo | Responsabilidad |
|---|---|
| `src/validators.py` | `luhn_ok`, `nit_dv_ok`, `normalize` |
| `src/pii_detector.py` | `find_candidates(text)` (sobre texto plano) y `detect_pii(pdf_bytes)` |
| `src/verifier.py` | `verify_redaction`, con lectura propia del PDF |

## Privacidad

- Las funciones trabajan con bytes y cadenas en memoria.
- No hay `print` ni `logging` de valores. Los errores no incluyen contenido.

## Datos de prueba y fixtures

- `scripts/generate_test_pdfs.py` construye en memoria los PDFs sintéticos: `mal_tachado`, `arriendo_sintetico`, `extracto_sintetico` (2 páginas, correo y cédula repetidos) y `sin_datos`. Solo escribe archivos con `write_examples`, en `examples/`.
- Se conservan `documento_sintetico.pdf` y `mal_tachado_sintetico.pdf` de una versión anterior. Quedan pendientes de retiro, con autorización, ahora que los reemplazos existen y están probados.
- `tests/conftest.py` expone los cuatro PDFs como fixtures (`pdf_arriendo`, `pdf_extracto`, `pdf_sin_datos`, `pdf_mal_tachado`), así las pruebas no dependen de archivos binarios.

## Hook

`.kiro/hooks/pruebas-al-guardar.json`: al guardar un `.py` de `src/` o `tests/` ejecuta `python -m pytest -q`. Es un comando de shell, no un prompt. Según la guía de Kiro solo reacciona a cambios hechos por el agente. Se comprobó su configuración (JSON válido y matcher con rutas de Windows y Unix) pero no se ha observado aún que se dispare.

## Limitaciones

- `locate_value` busca texto exacto: **un valor partido entre líneas no se ubica**. Un correo o una tarjeta partidos no se detectan y no se pueden redactar. Un móvil partido sí se detecta, pero produce una detección por cada fragmento y su valor incluye un salto de línea. No se amplían las reglas de detección por ahora; `test_limitacion_valores_partidos_entre_lineas_no_se_detectan_todos` fija este comportamiento.
- La verificación sí contempla texto partido del lado del resultado (R5), pero solo para los valores que se detectaron y seleccionaron.
- `search_for` no distingue mayúsculas. Un mismo valor se ubica en todas sus apariciones de la página.
- No hay OCR, así que los PDFs escaneados no se analizan.
