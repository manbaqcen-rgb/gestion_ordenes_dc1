"""
Generación del PDF institucional de la Orden de Servicio con ReportLab.

Se eligió ReportLab (Python puro) en vez de WeasyPrint porque
WeasyPrint depende de librerías del sistema operativo (Pango/Cairo)
que dan problemas de instalación según el sistema operativo/arquitectura
(típicamente Mac con chip Apple Silicon, o runtimes de despliegue sin
esas librerías). ReportLab se instala igual en cualquier lado con
'pip install reportlab', sin pasos adicionales.
"""
import io

import qrcode
from django.utils import timezone


def _generar_qr_imagen(data: str):
    """Devuelve un BytesIO con el PNG del QR, listo para reportlab.Image."""
    img = qrcode.make(data, box_size=4, border=1)
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)
    return buffer


def _moneda(valor) -> str:
    return f"${valor:,.0f}".replace(",", ".")


def generar_pdf_orden(orden) -> bytes:
    """
    Recibe una instancia de OrdenServicio (ya con consecutivo, es
    decir ya aprobada por el Coordinador) y devuelve los bytes del PDF.

    El import de reportlab se hace aquí adentro (no al nivel del
    módulo) para que, si algún día faltara instalar la librería, solo
    falle el intento puntual de generar un PDF y no todo el proyecto
    (ordenes/urls.py importa este archivo al arrancar Django).
    """
    try:
        from reportlab.lib import colors
        from reportlab.lib.enums import TA_LEFT, TA_RIGHT
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.lib.units import cm
        from reportlab.platypus import (
            Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
        )
    except ImportError as e:
        raise RuntimeError(
            "No se pudo generar el PDF: falta instalar la librería 'reportlab' "
            "('pip install reportlab')."
        ) from e

    # ---- Paleta e identidad visual (misma que el resto de la app) ----
    NAVY = colors.HexColor("#12233d")
    AMBER = colors.HexColor("#e0982a")
    LINE = colors.HexColor("#d9e0e7")
    MUTED = colors.HexColor("#6b7684")

    cotizacion = orden.cotizacion
    radicado = cotizacion.radicado
    items = list(cotizacion.items.all())

    etiqueta_style = ParagraphStyle(
        "etiqueta", fontName="Helvetica", fontSize=7, textColor=MUTED, leading=9,
    )
    valor_style = ParagraphStyle(
        "valor", fontName="Helvetica-Bold", fontSize=9.5, textColor=NAVY, leading=12,
    )
    celda_style = ParagraphStyle(
        "celda", fontName="Helvetica", fontSize=8.5, textColor=NAVY, leading=11,
    )
    header_tabla_style = ParagraphStyle(
        "header_tabla", fontName="Helvetica-Bold", fontSize=7.5, textColor=colors.white,
    )
    nombre_style = ParagraphStyle("nombre", fontName="Helvetica-Bold", fontSize=12, textColor=NAVY)
    slogan_style = ParagraphStyle("slogan", fontName="Helvetica", fontSize=8, textColor=MUTED)
    titulo_orden_style = ParagraphStyle(
        "titulo_orden", fontName="Helvetica", fontSize=8, textColor=MUTED, alignment=TA_RIGHT,
    )
    sello_style = ParagraphStyle(
        "sello", fontName="Courier-Bold", fontSize=20, textColor=NAVY, alignment=TA_RIGHT,
    )
    observaciones_style = ParagraphStyle(
        "observaciones", fontName="Helvetica", fontSize=8.5, textColor=NAVY, leading=11,
    )
    firma_nombre_style = ParagraphStyle(
        "firma_nombre", fontName="Helvetica", fontSize=8.5, textColor=NAVY, alignment=1,
    )
    firma_rol_style = ParagraphStyle(
        "firma_rol", fontName="Helvetica", fontSize=7.5, textColor=MUTED, alignment=1,
    )

    def p(texto, style):
        return Paragraph(str(texto) if texto not in (None, "") else "—", style)

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=letter,
        topMargin=1.6 * cm, bottomMargin=2 * cm, leftMargin=1.4 * cm, rightMargin=1.4 * cm,
    )

    elementos = []

    # ---- Encabezado: logo + nombre | título + sello + QR ----
    logo_cell = Table([[Paragraph("SGO", ParagraphStyle(
        "logo", fontName="Courier-Bold", fontSize=13, textColor=AMBER, alignment=1,
    ))]], colWidths=[1.2 * cm], rowHeights=[1.2 * cm])
    logo_cell.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), NAVY),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
    ]))

    marca_tabla = Table(
        [[logo_cell, Paragraph(
            "Sistema de Gestión de Órdenes de Servicio<br/>"
            f"<font size=8 color='#6b7684'>Distrito {orden.zona.nombre} · Mantenimiento</font>",
            nombre_style,
        )]],
        colWidths=[1.5 * cm, 8 * cm],
    )
    marca_tabla.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))

    qr_buffer = _generar_qr_imagen(
        f"ORDEN:{orden.consecutivo}\n"
        f"RADICADO:{radicado.numero}\n"
        f"PROVEEDOR:{cotizacion.proveedor.nit}\n"
        f"TOTAL:{orden.total}\n"
        f"FECHA:{orden.fecha_generacion:%Y-%m-%d}"
    )
    qr_img = Image(qr_buffer, width=1.9 * cm, height=1.9 * cm)

    sello_tabla = Table([[Paragraph(orden.consecutivo, sello_style)]], colWidths=[3.5 * cm])
    sello_tabla.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 1.5, NAVY),
        ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
    ]))

    caja_orden = Table(
        [[Paragraph("ORDEN DE SERVICIO", titulo_orden_style)],
         [Spacer(1, 3)],
         [sello_tabla],
         [Spacer(1, 6)],
         [qr_img]],
        colWidths=[5.5 * cm],
    )
    caja_orden.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "RIGHT")]))

    encabezado = Table([[marca_tabla, caja_orden]], colWidths=[10 * cm, 6.6 * cm])
    encabezado.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 0), (-1, -1), 2, NAVY),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
    ]))
    elementos.append(encabezado)
    elementos.append(Spacer(1, 10))

    # ---- Grilla de datos ----
    equipo_txt = (
        f"{radicado.equipo.sistema.nombre} · {radicado.equipo.nombre}"
        if radicado.equipo else "—"
    )
    encargado_txt = orden.encargado.get_full_name() or orden.encargado.username

    def celda(etiqueta, valor):
        return [p(etiqueta.upper(), etiqueta_style), p(valor, valor_style)]

    fila1 = [
        celda("Proveedor", cotizacion.proveedor.nombre),
        celda("NIT", cotizacion.proveedor.nit),
        celda("Fecha de generación", orden.fecha_generacion.strftime("%d/%m/%Y")),
        celda("Radicado", radicado.numero),
    ]
    fila2 = [
        celda("Negocio", radicado.negocio.nombre),
        celda("Ubicación", radicado.negocio.ciudad.nombre),
        celda("Sistema / Equipo", equipo_txt),
        celda("Encargado", encargado_txt),
    ]
    grilla_data = [
        [Table([[c[0]], [c[1]]], colWidths=[4.05 * cm]) for c in fila1],
        [Table([[c[0]], [c[1]]], colWidths=[4.05 * cm]) for c in fila2],
    ]
    grilla = Table(grilla_data, colWidths=[4.05 * cm] * 4)
    grilla.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.75, LINE),
        ("INNERGRID", (0, 0), (-1, -1), 0.75, LINE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    elementos.append(grilla)
    elementos.append(Spacer(1, 12))

    # ---- Tabla de ítems ----
    encabezados = ["Descripción", "Cuenta contable", "Cant.", "Unidad", "V. Unitario", "V. Total"]
    items_data = [[Paragraph(h, header_tabla_style) for h in encabezados]]
    for item in items:
        items_data.append([
            p(item.descripcion, celda_style),
            p(item.cuenta_contable, celda_style) if item.cuenta_contable else p("—", celda_style),
            p(f"{item.cantidad}", celda_style),
            p(item.unidad, celda_style),
            p(_moneda(item.valor_unitario), celda_style),
            p(_moneda(item.valor_total), celda_style),
        ])
    tabla_items = Table(
        items_data,
        colWidths=[5.4 * cm, 3.0 * cm, 1.6 * cm, 1.6 * cm, 2.2 * cm, 2.2 * cm],
        repeatRows=1,
    )
    tabla_items.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("LINEBELOW", (0, 1), (-1, -1), 0.75, LINE),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
    ]))
    elementos.append(tabla_items)
    elementos.append(Spacer(1, 10))

    # ---- Totales ----
    totales_data = [
        [p("Subtotal", etiqueta_style), p(_moneda(orden.subtotal), celda_style)],
        [p("Descuento", etiqueta_style), p(_moneda(orden.descuento), celda_style)],
        [p("IVA", etiqueta_style), p(_moneda(orden.iva), celda_style)],
        [Paragraph("Total", ParagraphStyle("t", fontName="Helvetica-Bold", fontSize=11, textColor=NAVY)),
         Paragraph(_moneda(orden.total), ParagraphStyle("tv", fontName="Helvetica-Bold", fontSize=11, textColor=NAVY, alignment=TA_RIGHT))],
    ]
    tabla_totales = Table(totales_data, colWidths=[3.5 * cm, 3.5 * cm])
    tabla_totales.setStyle(TableStyle([
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("LINEABOVE", (0, 3), (-1, 3), 1.5, NAVY),
        ("TOPPADDING", (0, 3), (-1, 3), 6),
    ]))
    envoltura_totales = Table([[tabla_totales]], colWidths=[16.6 * cm])
    envoltura_totales.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "RIGHT")]))
    elementos.append(envoltura_totales)
    elementos.append(Spacer(1, 12))

    # ---- Observaciones ----
    obs_contenido = Table(
        [[Paragraph("OBSERVACIONES", etiqueta_style)],
         [p(orden.observaciones, observaciones_style)]],
        colWidths=[16.6 * cm],
    )
    obs_contenido.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.75, LINE),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    elementos.append(obs_contenido)
    elementos.append(Spacer(1, 40))

    # ---- Firmas ----
    firmas = Table(
        [[p(cotizacion.proveedor.nombre, firma_nombre_style),
          p(encargado_txt, firma_nombre_style)],
         [p("Proveedor", firma_rol_style), p("Coordinador encargado", firma_rol_style)]],
        colWidths=[8.3 * cm, 8.3 * cm],
    )
    firmas.setStyle(TableStyle([
        ("LINEABOVE", (0, 0), (-1, 0), 0.75, NAVY),
        ("TOPPADDING", (0, 0), (-1, 0), 4),
    ]))
    elementos.append(firmas)

    def pie_de_pagina(canvas, doc_):
        canvas.saveState()
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(MUTED)
        canvas.drawCentredString(
            letter[0] / 2, 1.2 * cm,
            "Documento generado electrónicamente por el Sistema de Gestión de Órdenes de Servicio · "
            f"{timezone.now():%d/%m/%Y %H:%M}",
        )
        canvas.restoreState()

    doc.build(elementos, onFirstPage=pie_de_pagina, onLaterPages=pie_de_pagina)
    return buffer.getvalue()
