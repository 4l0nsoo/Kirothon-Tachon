---
inclusion: always
---

# TACHÓN — Steering de Producto

## Qué es TACHÓN

TACHÓN es una aplicación local que detecta datos personales en PDF con texto seleccionable, deja que la persona elija cuáles proteger, aplica una redacción real (elimina el texto, no solo lo tapa) y comprueba el resultado en un informe honesto. Todo se procesa localmente.

**Lema:** *Ocultar no es eliminar.*

## Usuario y contexto

**Usuarios objetivo:** personas y microempresas que comparten PDF por WhatsApp o correo (arriendos, extractos, comprobantes de pago).

**Problema que resuelve:** el usuario común tapa datos con un rectángulo negro en el editor, pero el texto queda debajo y se puede copiar. TACHÓN elimina el texto de verdad.

**Enfoque:** Social (inclusivo). Protege a quien no tiene asesoría técnica ni legal.

**Contexto legal:** la propia página de inscripción del Kirothon cita la Ley 1581 de 2012 para el tratamiento de datos personales.

## Alcance del MVP

### Obligatorio

- **Tipos de datos:** correos, teléfonos móviles colombianos, NIT con dígito de verificación, tarjetas con Luhn, números de identificación con contexto (cédula).
- **Flujo completo:** revisión por la persona, redacción real, PDF nuevo (el original nunca se toca), verificación e informe, descarga.
- **Interfaz:** zona de arrastre, lista de detecciones con casillas, vista previa, botón "Redactar", panel de informe.

### Opcional (solo si todo lo anterior está verde antes de las 16:15)

- Teléfonos fijos colombianos
- Caja manual para selección adicional

### Fuera de alcance

- OCR (PDFs escaneados)
- Fotos
- Nombres propios con NER o LLM
- Despliegue en la nube
- Login
- Base de datos

## Frases permitidas y prohibidas

### Permitidas

- «No se encontraron las coincidencias seleccionadas en el texto extraíble del resultado»
- «Procesamiento local»
- «Tus archivos no salen de este computador»

### Prohibidas

- «100 % seguro»
- «Elimina todo rastro»
- «Cumple la Ley 1581»
- Cualquier métrica sin medir

## Criterio de terminado

Una funcionalidad está terminada cuando:

1. El flujo completo funciona de punta a punta
2. Todos los tests relacionados están en verde
3. La tarea correspondiente en `tasks.md` está marcada como Done
4. El comportamiento está documentado en el README

**Regla:** no afirmes lo que no probaste. No prometas lo que no funciona.

## Diferenciación

**Existentes:** editores PDF de pago con redacción y detectores empresariales de datos personales (como Presidio).

**Limitación que atacamos:** el usuario común tapa con un rectángulo que no borra nada. Los detectores genéricos no cubren formatos colombianos ni entregan un archivo verificado.

**Qué hace diferente TACHÓN:**

- Todo es local
- Usa formatos colombianos (NIT, cédula, teléfonos +57)
- La redacción es real (elimina el texto, no lo tapa)
- Trae informe de verificación automática
- Quita metadatos del PDF resultante

## Demo de 10 segundos

1. Abrir un PDF "mal tachado" (con rectángulos negros encima)
2. Hacer Ctrl+A, copiar y pegar en un editor → aparece la cédula
3. Soltar el original en TACHÓN, un clic en "Redactar"
4. Copiar del resultado → no hay nada
5. Mostrar el informe: «7 de 7 eliminados, 0 coincidencias residuales»

**Evidencia:** informe y pegado vacío.
