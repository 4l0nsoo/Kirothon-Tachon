---
inclusion: always
---

# TACHÓN — Steering de Privacidad

## Principio fundamental

**Nada sale del computador.** TACHÓN es una aplicación completamente local. No se envían datos a servicios externos, APIs en la nube, ni servidores remotos.

## Reglas de privacidad

### 1. Sin red ni servicios externos

- No usar servicios de APIs externas (AWS, Google Cloud, OpenAI, etc.)
- No enviar datos a ningún endpoint remoto
- No realizar llamadas HTTP/HTTPS que transmitan contenido del documento
- Telemetría de Streamlit **desactivada** con `browser.gatherUsageStats = false` en `.streamlit/config.toml`

### 2. Prohibido registrar valores detectados

**Nunca** registrar los valores de datos personales detectados en:

- Logs (ni con `logging`, ni con `print` para depuración)
- Consola o salida estándar
- Mensajes de excepción o traza de error
- Archivos de depuración

**Permitido:** registrar metadatos (tipo de dato, cantidad, página) sin el valor real.

Ejemplo correcto:
```python
logger.info(f"Detectados {len(detections)} datos personales: {Counter(d['type'] for d in detections)}")
```

Ejemplo **prohibido:**
```python
logger.info(f"Detectada cédula: {value}")  # ❌ NUNCA
```

### 3. No sobrescribir el original

El PDF o imagen original nunca se modifica. Siempre se genera un nuevo archivo.

### 4. No escribir archivos temporales con contenido

- Todas las funciones trabajan con **bytes en memoria**
- No escribir archivos temporales que contengan el contenido del documento
- Si es absolutamente necesario escribir algo temporal (ej: renderizado), borrarlo inmediatamente después de usar

### 5. Solo datos sintéticos en pruebas y demos

**Nunca** usar documentos reales de personas reales para:

- Ejemplos en el repositorio (`examples/`)
- Datos de prueba (`tests/`)
- Demos en vivo

**Solo datos evidentemente ficticios:**

- Correos: `usuario@example.test`
- Móviles: `300 000 0001`
- Tarjeta de prueba pública: `4111 1111 1111 1111`
- Cédulas: `1.000.000.001`
- NIT: generar con el propio validador

### 6. No prometer protección absoluta

**Prohibido** usar frases como:

- «100 % seguro»
- «Elimina todo rastro»
- «Cumple la Ley 1581»
- «Garantiza total privacidad»

**Permitido:**

- Declarar explícitamente qué se comprobó y qué no
- Mencionar las limitaciones conocidas
- Usar lenguaje honesto: «no se encontraron las coincidencias seleccionadas en el texto extraíble del resultado»

### 7. Declarar siempre el alcance de la verificación

El informe de verificación **debe** incluir:

- Qué se comprobó: texto extraíble y metadatos
- Qué **no** se comprobó: imágenes, adjuntos, PDFs escaneados

**Nunca** ocultar limitaciones. Si `apply_redactions` falla en un caso, documentarlo como limitación en el README y el informe.

### 8. Metadatos

El PDF resultante debe tener sus metadatos limpios:

- Título, autor, creador, productor: vacíos o valores genéricos
- Fecha de creación: removida o normalizada
- No incluir información del sistema del usuario

### 9. Verificación de privacidad antes de entregar

**Checklist de privacidad (marcar a las 17:10):**

- [ ] Cero valores personales en logs (revisar con `grep -r "value" src/` y verificar que solo aparezca en contextos seguros)
- [ ] `browser.gatherUsageStats = false` en `.streamlit/config.toml`
- [ ] Test `test_no_se_registran_valores` en verde (usa `caplog` y `capsys` de pytest)
- [ ] El original nunca se modifica (test `test_original_intacto`)
- [ ] Solo PDFs sintéticos en `examples/`
- [ ] README declara limitaciones claramente

### 10. Control de logs en producción

Si algo falla, los mensajes de error deben ser útiles para el usuario **sin revelar contenido**:

**Ejemplo correcto:**
```python
raise ValueError("El PDF está cifrado y no se puede procesar")
```

**Ejemplo prohibido:**
```python
raise ValueError(f"No se pudo procesar el valor {value}")  # ❌
```

## Contexto legal

La página de inscripción del Kirothon cita la Ley 1581 de 2012 para el tratamiento de datos personales. TACHÓN no pretende ofrecer asesoría legal ni garantizar cumplimiento, pero:

- **Ayuda** a las personas a reducir riesgo al compartir documentos
- **No envía** datos a terceros
- **Es honesto** sobre lo que hace y lo que no

## Test de privacidad obligatorio

`test_no_se_registran_valores` debe usar `caplog` y `capsys` de pytest para:

1. Procesar un PDF con datos personales
2. Capturar toda la salida de logs y consola
3. Buscar patrones de datos personales (email, teléfono, cédula, etc.)
4. **Exigir cero coincidencias**

Este test debe pasar antes del congelamiento funcional (16:45).
