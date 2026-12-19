# 🛡️ TACHÓN

**Tu información, realmente protegida**

> *Ocultar no es eliminar.*

Aplicación local que detecta datos personales en PDF, permite elegir cuáles proteger, aplica redacción real (elimina el texto, no solo lo tapa) y verifica el resultado.

## 🎯 Problema que resuelve

Muchas personas tapan datos sensibles con un rectángulo negro en el editor, pero **el texto queda debajo y se puede copiar**. TACHÓN elimina el texto de verdad.

## ✨ Características

- 📧 Detecta correos, teléfonos +57, NIT, tarjetas, cédulas
- ✅ Revisión humana antes de redactar
- 🔒 Redacción real con PyMuPDF
- 📊 Informe de verificación automática
- 🏠 100% local, sin envío de datos
- 🧹 Limpia metadatos del PDF

## 🚀 Instalación y uso

```bash
# Instalar dependencias
pip install -r requirements.txt

# Ejecutar la aplicación
streamlit run app.py
```

Luego abre tu navegador en `http://localhost:8501`

## 📋 Requisitos

- Python 3.11+
- Streamlit
- PyMuPDF
- pytest

## 🧪 Pruebas

```bash
pytest -q
```

## 🎓 Proyecto Kirothon Univalle 2026

Desarrollado con Kiro para el hackathon híbrida de Kiro organizada por AWS Student Builder Group Univalle.

**Equipo:** 3 integrantes  
**Enfoque:** Social (inclusivo)  
**Stack:** Python + Streamlit + PyMuPDF

## 🔐 Privacidad

- **Todo es local:** tus archivos no salen del computador
- **Sin telemetría:** desactivada en Streamlit
- **Sin logs de valores:** no se registran datos detectados
- **Original intacto:** nunca se modifica el archivo original

## 📝 Estado del proyecto

🚧 **En desarrollo activo** — Preparación para hackathon del 19 de diciembre de 2026

### Completado
- [x] Estructura del proyecto
- [x] Configuración de Streamlit
- [x] Steering files de Kiro
- [x] Interfaz base de app.py

### Pendiente
- [ ] Módulo de extracción de texto (Integrante 2)
- [ ] Módulo de detección de PII (Integrante 3)
- [ ] Módulo de redacción (Integrante 2)
- [ ] Módulo de verificación (Integrante 3)
- [ ] Integración completa (Integrante 1)
- [ ] Suite de tests (Integrante 3)
- [ ] Generador de PDFs sintéticos (Integrante 3)

## 🤝 Cómo usamos Kiro

*(Esta sección se completará durante el desarrollo)*

- **Specs:** 
- **Steering:** `product.md`, `tech.md`, `privacy.md`
- **Hooks:**
- **MCP / Powers / Skills:**

## ⚠️ Limitaciones conocidas

- Solo PDFs con texto seleccionable (no escaneados)
- No detecta nombres propios
- No procesa imágenes embebidas
- Verificación basada en texto extraíble únicamente

## 📄 Licencia

MIT License - Kirothon Univalle 2026
