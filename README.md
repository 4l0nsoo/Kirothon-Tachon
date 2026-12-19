# 🛡️ TACHÓN

**Tu información, realmente protegida**

> *Ocultar no es eliminar.*

Aplicación de **procesamiento local** que detecta posibles datos personales en PDF con texto seleccionable, permite elegir cuáles proteger, aplica redacción real con PyMuPDF (elimina el texto, no solo lo tapa) y presenta una verificación e informe honesto con valores enmascarados.

## 🎯 Problema que resuelve

Muchas personas tapan datos sensibles con un rectángulo negro en un editor, pero **el texto queda debajo y se puede copiar**. TACHÓN elimina el texto bajo la caja redactada y comprueba si las coincidencias seleccionadas siguen apareciendo en el texto extraíble del resultado.

## ✨ Características implementadas

- 📄 Información del PDF cargado (nombre, número de páginas y si tiene texto extraíble)
- ✅ Revisión humana por tipo con casillas, preselección de confianza alta y botones **Seleccionar todo** / **Ninguno**
- 🖼️ Vista previa de la página en memoria con cajas de color por tipo de dato
- 🔒 Redacción real con PyMuPDF (`apply_redactions`) y descarga como `<nombre>_redactado.pdf` sin modificar el original
- 📋 Panel **Prueba de copiado** (coincidencias seleccionadas antes vs. después en texto extraíble)
- 📊 Informe de verificación con valores enmascarados, control de no seleccionados, metadatos, alcance y limitaciones
- 🧹 Limpieza de metadatos del PDF resultante (título, autor, asunto, palabras clave, fechas y XMP)
- 🏠 Procesamiento local en memoria y telemetría de Streamlit desactivada (`gatherUsageStats = false`)

## 🚀 Instalación y ejecución

```powershell
# Crear y activar entorno virtual (recomendado)
python -m venv .venv
.venv\Scripts\Activate.ps1

# Instalar dependencias
pip install -r requirements.txt

# Ejecutar la aplicación
streamlit run app.py
```

Luego abre `http://localhost:8501` en tu navegador.

### Requisitos

- Python 3.11+
- `streamlit`
- `pymupdf`
- `pytest`

## 🧪 Pruebas

```powershell
pytest -q
```

Última ejecución verificada en este repo: **`34 passed in 0.14s`** (`tests/test_validators.py`).

Adicionalmente se verificó de punta a punta en memoria con PDF sintético (PyMuPDF 2.3):
- `inspect_pdf` sobre PDF con texto, PDF sin texto, bytes basura y PDF cifrado (`ValueError` controlado en español sin contenido del documento).
- Flujo completo (`extract_text`, `locate_value`, `render_preview`, `redact_pdf`, `count_matches`, `generate_report`): el correo sintético pasa de `1` coincidencia antes a `0` después, el texto no seleccionado se conserva y el original no cambia.
- `streamlit.testing.v1.AppTest`: la aplicación arranca sin excepciones y muestra de forma permanente el indicador de procesamiento local y el banner de modo demostración cuando faltan módulos de Integrante 3.

## 📦 Estado real de los módulos

| Módulo | Dueño | Estado |
|--------|-------|--------|
| `src/contracts.py` | Integrante 1 | Implementado (contrato compartido de tipos) |
| `src/report_generator.py` | Integrante 1 | Implementado (`mask_value`, `generate_report`, `count_matches`, `inspect_pdf`, selección y `render_preview`) |
| `app.py` | Integrante 1 | Implementado (flujo completo en Streamlit; usa stubs claramente marcados si faltan módulos de Integrante 3) |
| `src/text_extractor.py` | Integrante 2 | Implementado (`extract_text`, `locate_value`) |
| `src/redactor.py` | Integrante 2 | Implementado (`redact_pdf` con `apply_redactions` y limpieza de metadatos) |
| `src/validators.py` y `tests/test_validators.py` | Integrante 3 | Implementado (34 pruebas en verde) |
| `src/pii_detector.py` | Integrante 3 | Pendiente en `main` — `app.py` activa un fallback **MODO DEMOSTRACIÓN** (solo correos por regex) |
| `src/verifier.py` | Integrante 3 | Pendiente en `main` — `app.py` activa un fallback **MODO DEMOSTRACIÓN** (texto extraíble y metadatos) |
| `scripts/generate_test_pdfs.py` y `examples/` | Integrante 3 | Pendiente en `main` |

Cuando `src/pii_detector.py` y `src/verifier.py` se incorporen a `main`, `app.py` los carga automáticamente y oculta el aviso de modo demostración.

## 🤝 Cómo usamos Kiro

Se documenta únicamente lo realizado y verificable en este repositorio:

- **Steering (`.kiro/steering/`):** tres archivos con `inclusion: always`:
  - `product.md`: alcance del MVP, fuera de alcance, frases permitidas/prohibidas y criterio de terminado.
  - `tech.md`: stack congelado (Python 3.11+, Streamlit, PyMuPDF, pytest), contrato compartido y bytes en memoria.
  - `privacy.md`: procesamiento local, telemetría desactivada y prohibición de registrar valores detectados en logs, consola o excepciones.
  - *Ejemplo concreto de regla respetada:* ni `app.py` ni `src/report_generator.py` exponen `str(e)` de excepciones inesperadas ni contienen `print`/`logging` con valores detectados (`Select-String` sin coincidencias).
- **Specs (`.kiro/specs/interfaz-informe/`):** spec completa con flujo *Requirements-First* (`requirements.md`, `design.md` y `tasks.md`):
  - **8 requisitos EARS** trazados al código de `src/report_generator.py` y `app.py`.
  - **19 de 21 subtareas verificadas y marcadas `[x]`** (`1.1–1.7`, `2.1–2.9` y `3.1–3.3`). Quedan pendientes de recorrido visual manual en navegador `2.10` (`[-]`) y `3.4` (`[ ]`).
- **Qué encontró y ayudó a corregir Kiro (ejemplo real):**
  - Verificó en `.venv` (PyMuPDF 2.3) que `pymupdf.PDF_REDACT_IGNORE_TEXT` no existía en `src/redactor.py` y se reemplazó por `PDF_REDACT_LINE_ART_NONE` + `PDF_REDACT_TEXT_REMOVE`.
  - Detectó que `src/text_extractor.py` importaba `PageText` cuando no existía en `src/contracts.py` (se actualizó a `list[dict]`).
  - Señaló que `str(e)` en los `ValueError` de `text_extractor.py` y `redactor.py` podía filtrar contenido del documento; se reemplazó por mensajes fijos en español con `from None`.
- **Hooks / MCP / Powers / Skills:** no se configuraron hooks, MCP, Powers ni skills en `.kiro/` para esta versión del repositorio.
- **Revisión humana:** se revisaron manualmente el contrato congelado, la resolución de conflictos en `app.py`, la ausencia de frases prohibidas, la salida de `pytest -q` y la prueba de extremo a extremo con PDF sintético en memoria.

## 🔐 Privacidad

- **Procesamiento local:** tus archivos no salen de este computador.
- **Sin telemetría:** `gatherUsageStats = false` en `.streamlit/config.toml`.
- **Sin logs de valores:** no se registran datos detectados en consola, logs ni excepciones.
- **Original intacto:** el PDF cargado se procesa en memoria y nunca se modifica ni se escribe a disco.

## ⚠️ Limitaciones conocidas

- Solo admite PDFs con texto seleccionable (no OCR ni PDFs escaneados).
- No procesa imágenes embebidas ni archivos adjuntos.
- No detecta nombres propios con NER ni LLM.
- La verificación comprueba únicamente el texto extraíble y los metadatos; cuando corresponde, se expresa como: *«No se encontraron las coincidencias seleccionadas en el texto extraíble del resultado»*.
- Mientras `src/pii_detector.py` y `src/verifier.py` no estén en `main`, la aplicación muestra un banner de **MODO DEMOSTRACIÓN** y solo detecta correos electrónicos de ejemplo.
- En `src/redactor.py`, `creator` y `producer` se escriben como `"TACHÓN"`; debe mantenerse alineado con `src/verifier.py` cuando se integre.

## 🎓 Proyecto Kirothon Univalle 2026

Desarrollado para Kirothon Univalle 2026 (AWS Student Builder Group Univalle).

**Equipo:** 3 integrantes · **Stack:** Python 3.11+ · Streamlit · PyMuPDF · pytest

## 📄 Licencia

MIT License — Kirothon Univalle 2026
