"""
TACHÓN - Tu información, realmente protegida
Aplicación local para redacción real de datos personales en PDF

Integrante 1: Interfaz, integración, README, entrega final y pitch
"""

import streamlit as st
from typing import Optional

# Importar módulos del Integrante 2
try:
    from src.text_extractor import extract_text, locate_value
    from src.redactor import redact_pdf
    MODULES_AVAILABLE = True
except ImportError as e:
    MODULES_AVAILABLE = False
    import_error = str(e)

# Configuración de la página
st.set_page_config(
    page_title="TACHÓN - Tu información, realmente protegida",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# CSS personalizado
st.markdown("""
<style>
    .local-badge {
        background-color: #1a472a;
        color: #4ade80;
        padding: 0.5rem 1rem;
        border-radius: 0.5rem;
        font-weight: bold;
        display: inline-block;
        margin: 1rem 0;
    }
    .stFileUploader {
        border: 2px dashed #4ade80;
        border-radius: 1rem;
        padding: 2rem;
    }
    .page-preview {
        background-color: #1e293b;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
        font-family: monospace;
        font-size: 0.85rem;
        max-height: 300px;
        overflow-y: auto;
    }
</style>
""", unsafe_allow_html=True)

def main():
    """Punto de entrada principal de la aplicación"""

    # Header
    col1, col2 = st.columns([3, 1])
    with col1:
        st.title("🛡️ TACHÓN")
        st.subheader("Tu información, realmente protegida")
    with col2:
        st.markdown('<div class="local-badge">📍 Procesamiento local</div>', unsafe_allow_html=True)

    st.markdown("---")
    st.info("🔒 **Tus archivos no salen de este computador** — Todo el procesamiento es completamente local")

    # Verificar módulos disponibles
    if not MODULES_AVAILABLE:
        st.error(f"⚠️ Error al importar módulos: {import_error}")
        st.stop()

    # Zona de carga
    st.header("1. Cargar documento")
    uploaded_file = st.file_uploader(
        "Arrastra tu PDF aquí o haz clic para seleccionar",
        type=['pdf'],
        help="Solo archivos PDF con texto seleccionable"
    )

    if uploaded_file is not None:
        try:
            # Leer bytes del archivo
            pdf_bytes = uploaded_file.read()

            # Mostrar información del archivo
            st.success(f"✅ Archivo cargado: **{uploaded_file.name}** ({len(pdf_bytes):,} bytes)")

            # === INTEGRACIÓN: Extracción de texto ===
            with st.spinner("Extrayendo texto del PDF..."):
                try:
                    pages_text = extract_text(pdf_bytes)
                    st.success(f"✅ Texto extraído: {len(pages_text)} páginas")

                    # Mostrar preview del texto extraído
                    with st.expander("📄 Ver texto extraído", expanded=False):
                        for page_data in pages_text[:3]:  # Mostrar primeras 3 páginas
                            st.markdown(f"**Página {page_data['page'] + 1}**")
                            preview_text = page_data['text'][:500]
                            if len(page_data['text']) > 500:
                                preview_text += "..."
                            st.markdown(f'<div class="page-preview">{preview_text}</div>',
                                      unsafe_allow_html=True)

                        if len(pages_text) > 3:
                            st.info(f"Mostrando 3 de {len(pages_text)} páginas")

                    # Guardar en session_state para uso posterior
                    st.session_state['pdf_bytes'] = pdf_bytes
                    st.session_state['pages_text'] = pages_text

                except ValueError as e:
                    st.error(f"❌ {str(e)}")
                    st.stop()

            # === Sección de detección (placeholder para Integrante 3) ===
            st.header("2. Revisar datos detectados")
            with st.expander("Ver detalles de detección", expanded=True):
                st.warning("⚠️ Módulo de detección en desarrollo (Integrante 3)")
                st.info("""
                **Próximamente:**
                - Detección de correos electrónicos
                - Teléfonos móviles colombianos (+57)
                - NIT con dígito de verificación
                - Tarjetas de crédito (validación Luhn)
                - Cédulas con contexto
                """)
                # TODO: Llamar a pii_detector.detect_pii(pdf_bytes)
                # TODO: Mostrar lista de detecciones con casillas

            # === Demo de redacción (con datos de ejemplo) ===
            st.header("3. Redactar")

            st.info("💡 **Demo:** Puedes probar la redacción con datos de ejemplo")

            # Crear detecciones de ejemplo para demo
            demo_detections = []
            if st.checkbox("🧪 Usar datos de ejemplo para demo"):
                st.write("**Detecciones de ejemplo:**")

                # Buscar algunos valores comunes para demo
                for page_data in pages_text[:2]:  # Solo primeras 2 páginas
                    text = page_data['text']
                    page_num = page_data['page']

                    # Buscar emails (simple)
                    import re
                    emails = re.findall(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', text)
                    for idx, email in enumerate(emails[:3]):  # Max 3 por página
                        try:
                            bboxes = locate_value(pdf_bytes, page_num, email)
                            if bboxes:
                                demo_detections.append({
                                    'id': f'p{page_num}-EMAIL-{idx}',
                                    'type': 'EMAIL',
                                    'value': email,
                                    'page': page_num,
                                    'bbox': bboxes[0],
                                    'confidence': 'alta',
                                    'rule': 'regex_email',
                                    'selected': st.checkbox(f"📧 {email} (página {page_num + 1})",
                                                          key=f'demo_{page_num}_{idx}')
                                })
                        except:
                            pass

                if demo_detections:
                    st.success(f"Se encontraron {len(demo_detections)} valores de ejemplo")

                    # Botón de redacción
                    if st.button("🔒 Redactar seleccionados", type="primary"):
                        selected = [d for d in demo_detections if d['selected']]

                        if not selected:
                            st.warning("No hay valores seleccionados")
                        else:
                            with st.spinner(f"Redactando {len(selected)} valores..."):
                                try:
                                    output_pdf = redact_pdf(pdf_bytes, demo_detections)

                                    st.success(f"✅ PDF redactado exitosamente")

                                    # Ofrecer descarga
                                    output_filename = uploaded_file.name.replace('.pdf', '_redactado.pdf')
                                    st.download_button(
                                        label="📥 Descargar PDF redactado",
                                        data=output_pdf,
                                        file_name=output_filename,
                                        mime="application/pdf"
                                    )

                                    st.info(f"""
                                    **Redacción completada:**
                                    - {len(selected)} valores eliminados
                                    - Metadatos limpios
                                    - Texto realmente eliminado (no solo tapado)
                                    """)

                                except ValueError as e:
                                    st.error(f"❌ {str(e)}")
                else:
                    st.info("No se encontraron emails en las primeras páginas para demo")
            else:
                st.button("🔒 Redactar seleccionados", type="primary", disabled=True)
                st.caption("Habilita el modo demo o espera a que el módulo de detección esté listo")

            # === Verificación (placeholder para Integrante 3) ===
            st.header("4. Verificación")
            with st.expander("Ver informe de verificación"):
                st.info("El informe de verificación se mostrará después de la redacción")
                st.caption("⏳ Módulo de verificación en desarrollo (Integrante 3)")
                # TODO: Llamar a verifier.verify_redaction(original, output, detections)
                # TODO: Mostrar panel "Prueba de copiado"

        except Exception as e:
            st.error(f"❌ Error al procesar el archivo: {str(e)}")
            with st.expander("Ver detalles del error"):
                st.code(str(e))

    else:
        # Estado vacío
        st.markdown("""
        ### 👋 Bienvenido a TACHÓN

        **¿Qué hace TACHÓN?**
        - Detecta datos personales en tus PDF (cédula, NIT, teléfono, correo, tarjeta)
        - Te permite elegir qué proteger
        - Aplica redacción real (elimina el texto, no solo lo tapa)
        - Verifica el resultado y te entrega un informe

        **Lema:** *Ocultar no es eliminar.*

        ---

        **Tipos de datos que detecta:**
        - 📧 Correos electrónicos
        - 📱 Teléfonos móviles colombianos (+57)
        - 🏢 NIT con dígito de verificación
        - 💳 Tarjetas de crédito (validación Luhn)
        - 🆔 Cédulas de ciudadanía (con contexto)

        **¿Por qué TACHÓN?**

        Muchas personas tapan datos con un rectángulo negro en el editor,
        pero el texto queda debajo y se puede copiar.

        TACHÓN **elimina el texto de verdad**.
        """)

        # Demo rápida
        with st.expander("🎬 Demo: ¿Por qué necesitas TACHÓN?"):
            st.markdown("""
            **Prueba esto con un PDF mal tachado:**
            1. Abre el PDF en un visor
            2. Presiona Ctrl+A (seleccionar todo)
            3. Copia y pega en un editor de texto
            4. ¡Sorpresa! 😱 El dato "oculto" aparece

            **Con TACHÓN:**
            - El texto se elimina realmente del PDF
            - Al copiar y pegar: no hay nada
            - Incluye informe de verificación
            """)

    # Footer
    st.markdown("---")
    st.caption("TACHÓN · Kirothon Univalle 2026 · Procesamiento 100% local · Sin envío de datos")

if __name__ == "__main__":
    main()
