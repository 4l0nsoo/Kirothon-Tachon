# Tareas: detección y verificación

Una tarea pasa a Done solo cuando su implementación existe y sus pruebas están en verde.
Última ejecución completa: `python -m pytest -q` desde la raíz, 131 pruebas en verde.
Los criterios (R1–R8 y reglas A1–A10) y su cobertura están en `requirements.md`.

- [x] **T1. Validadores** (R1). `src/validators.py`, `tests/test_validators.py`.
- [x] **T2. Detección por reglas sobre texto** (R1, R2, A1–A6). `find_candidates` en `src/pii_detector.py`, pruebas en `tests/test_pii_detector.py`.
- [x] **T3. Generador de PDFs sintéticos** (R3, A9). `scripts/generate_test_pdfs.py` genera los cuatro PDFs del plan en `examples/` (`mal_tachado.pdf`, `arriendo_sintetico.pdf`, `extracto_sintetico.pdf`, `sin_datos.pdf`) y `tests/conftest.py` los expone como fixtures. Los dos PDFs de la versión anterior (`documento_sintetico.pdf`, `mal_tachado_sintetico.pdf`) se conservan hasta que se autorice su retiro.
- [x] **T4. Integración `detect_pii` con el PDF** (A7). Usa `extract_text` y `locate_value`. Corregida tras la revisión: detecciones anidadas y tipo por aparición. Limitación declarada: valores partidos entre líneas no se detectan (ver `requirements.md`).
- [x] **T5. Verificador independiente** (R5–R8). `src/verifier.py`, `tests/test_verifier.py`. Corregido el falso aprobado con valores partidos por saltos de línea, espacios o guiones. Incluye la prueba central `test_redaccion_elimina_el_texto`.
- [x] **T6. Errores y privacidad** (R4, A8, A9). `tests/test_privacy.py` y `test_errores_controlados` (PDF inválido, vacío, cifrado y sin texto). Pruebas obligatorias del plan: 13 de 13 presentes con su nombre exacto.
- [ ] **T7. Hook de pytest** en `.kiro/hooks/pruebas-al-guardar.json`. Renombrado y configuración verificada (JSON válido, matcher con rutas de Windows y Unix, comando `python -m pytest -q`). Falta observar que se dispare al guardar en una sesión nueva de Kiro: no se ha comprobado.

## Pendiente fuera de estas tareas

- Retirar `examples/documento_sintetico.pdf` y `examples/mal_tachado_sintetico.pdf`: requiere autorización.
- Checklist de privacidad de `privacy.md` (17:10): «README declara limitaciones» depende del dueño del README.
- Integración en `app.py` (Integrante 1).
- Commits, push y merge a `main`: sin hacer, requieren autorización.

## Registro de defectos encontrados por las pruebas y la revisión

1. `detect_pii` generaba detecciones anidadas del mismo tipo (`300 000 0001` dentro de `+57 300 000 0001`).
2. `detect_pii` asignaba un tipo equivocado cuando el mismo número aparecía en dos contextos (cédula y móvil).
3. `verify_redaction` daba por eliminado un correo seleccionado que seguía en el resultado partido por un salto de línea (falso aprobado).
