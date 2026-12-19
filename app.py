"""
TACHÓN - Tu información, realmente protegida
Aplicación local para redacción real de datos personales en PDF

Integrante 1: Interfaz, integración, README, entrega final y pitch
"""

import streamlit as st
from typing import Optional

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
            
            # TODO: Extraer información básica del PDF
            # TODO: Llamar a text_extractor.extract_text(pdf_bytes)
            st.info("ℹ️ **Próximos pasos:** Integración con módulo de extracción de texto")
            
            # Placeholder para detección
            st.header("2. Revisar datos detectados")
            with st.expander("Ver detalles de detección", expanded=True):
                st.warning("⚠️ Módulo de detección en desarrollo")
                # TODO: Llamar a pii_detector.detect_pii(pdf_bytes)
                # TODO: Mostrar lista de detecciones con casillas
            
            # Placeholder para redacción
            st.header("3. Redactar")
            if st.button("🔒 Redactar seleccionados", type="primary", disabled=True):
                st.info("Funcionalidad en desarrollo")
                # TODO: Llamar a redactor.redact_pdf(pdf_bytes, selected_detections)
            
            # Placeholder para verificación
            st.header("4. Verificación")
            with st.expander("Ver informe de verificación"):
                st.info("El informe de verificación se mostrará después de la redacción")
                # TODO: Llamar a verifier.verify_redaction(original, output, detections)
                # TODO: Mostrar panel "Prueba de copiado"
        
        except Exception as e:
            st.error(f"❌ Error al procesar el archivo: {str(e)}")
            # No mostrar traza completa al usuario
    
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
