# Requirements Document

## Introduction

Esta spec define la interfaz de TACHÓN (`app.py`) y el generador de informe (`src/report_generator.py`), a cargo del Integrante 1. La interfaz recibe un PDF, muestra las detecciones para que la persona elija cuáles proteger, genera el PDF redactado y presenta la prueba de copiado y el informe de verificación. Todo el procesamiento es local y en bytes en memoria.

Los ocho requisitos son los acordados por el equipo. Su redacción se conserva; solo el Requisito 2 se separa en tres criterios para que cada uno sea verificable por separado.

Fuera del alcance de esta spec: los módulos `contracts.py`, `text_extractor.py`, `redactor.py`, `pii_detector.py`, `verifier.py` y la carpeta `tests/`.

## Glossary

- **Sistema**: la aplicación TACHÓN, es decir la interfaz Streamlit (`app.py`) junto con el generador de informe (`src/report_generator.py`).
- **Persona**: usuaria o usuario que carga el PDF en el Sistema.
- **Detección**: dato personal encontrado en el PDF, con la estructura `Detection` definida en `src/contracts.py`.
- **Tipo de dato**: valor del campo `type` de una Detección (`EMAIL`, `PHONE_CO`, `NIT`, `CARD`, `ID_CO`).
- **Confianza alta**: Detección cuyo campo `confidence` es `"alta"`.
- **Texto extraíble**: texto que PyMuPDF puede extraer de las páginas del PDF.
- **Vista previa**: imagen PNG de una página, renderizada en memoria, con cajas de color dibujadas sobre las Detecciones.
- **PDF redactado**: PDF nuevo producido por `redact_pdf`; el original no se modifica.
- **Prueba de copiado**: panel que compara cuántas coincidencias seleccionadas hay en el Texto extraíble del original y del PDF redactado.
- **Informe de verificación**: resultado de `generate_report`, construido a partir de `VerificationResult`, con valores enmascarados.
- **Alcance de la verificación**: declaración de qué se comprobó (texto extraíble y metadatos) y qué no (imágenes, adjuntos, PDFs escaneados).
- **Error controlado**: `ValueError` con mensaje en español y sin contenido del documento, lanzado por los módulos del proyecto.
- **Traza interna**: traceback, nombre de excepción o texto técnico de una excepción no controlada.
- **Indicador de procesamiento local**: texto visible en la interfaz que declara que el procesamiento es local.

## Requirements

### Requirement 1: Información del PDF cargado

**User Story:** Como persona que comparte PDF, quiero ver al cargar mi archivo su nombre, páginas y si tiene texto, para saber si TACHÓN puede procesarlo.

#### Acceptance Criteria

1. WHEN la Persona cargue un PDF, THE Sistema SHALL mostrar el nombre, el número de páginas y si tiene Texto extraíble.

### Requirement 2: Lista de detecciones y selección

**User Story:** Como persona, quiero revisar las detecciones por tipo y elegir cuáles proteger, para controlar qué se redacta.

#### Acceptance Criteria

1. THE Sistema SHALL listar las Detecciones por Tipo de dato, cada una con una casilla.
2. THE Sistema SHALL preseleccionar las Detecciones de Confianza alta.
3. THE Sistema SHALL ofrecer las acciones «seleccionar todo» y «ninguno».

### Requirement 3: Vista previa con cajas de color

**User Story:** Como persona, quiero ver la página con los datos marcados por color, para ubicar qué se va a proteger.

#### Acceptance Criteria

1. THE Sistema SHALL mostrar una Vista previa de la página con cajas de color por Tipo de dato.

### Requirement 4: Redacción y descarga

**User Story:** Como persona, quiero generar y descargar un PDF nuevo con los datos elegidos eliminados, para compartirlo sin exponerlos.

#### Acceptance Criteria

1. WHEN la Persona pulse «Redactar», THE Sistema SHALL generar el PDF redactado y ofrecer su descarga como `<nombre>_redactado.pdf`.

### Requirement 5: Prueba de copiado

**User Story:** Como persona, quiero ver una prueba de copiado, para comprobar que el dato ya no se puede copiar del resultado.

#### Acceptance Criteria

1. THE Sistema SHALL mostrar un panel «Prueba de copiado» con la cantidad de coincidencias seleccionadas presentes en el Texto extraíble antes y después de la redacción.

### Requirement 6: Informe de verificación

**User Story:** Como persona, quiero un informe honesto de lo que se verificó, para conocer sus límites.

#### Acceptance Criteria

1. THE Sistema SHALL mostrar el Informe de verificación con su Alcance de la verificación y sus limitaciones.

### Requirement 7: Errores sin trazas internas

**User Story:** Como persona, quiero mensajes de error claros, para entender qué pasó sin ver detalles técnicos.

#### Acceptance Criteria

1. IF ocurre un error, THEN THE Sistema SHALL mostrar un mensaje claro sin Trazas internas.

### Requirement 8: Indicador de procesamiento local

**User Story:** Como persona, quiero ver siempre que el procesamiento es local, para confiar en que mis archivos no salen del computador.

#### Acceptance Criteria

1. THE Sistema SHALL mostrar de forma permanente el Indicador de procesamiento local.
