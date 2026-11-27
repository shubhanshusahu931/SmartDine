import io
from decimal import Decimal
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from app.models.order import Order
from app.models.restaurant import Restaurant

def generate_order_invoice_pdf(order: Order, restaurant: Restaurant) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36
    )

    styles = getSampleStyleSheet()
    
    # Custom Styles
    brand_orange = colors.HexColor("#FF6633")
    dark_charcoal = colors.HexColor("#101114")
    muted_grey = colors.HexColor("#64748B")
    table_border = colors.HexColor("#E2E8F0")

    title_style = ParagraphStyle(
        'InvoiceTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=20,
        leading=24,
        textColor=dark_charcoal,
    )
    
    restaurant_sub_style = ParagraphStyle(
        'RestaurantSub',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=muted_grey,
    )

    h2_style = ParagraphStyle(
        'InvoiceH2',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=16,
        textColor=brand_orange,
    )

    cell_style = ParagraphStyle(
        'Cell',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=13,
        textColor=dark_charcoal
    )

    cell_bold = ParagraphStyle(
        'CellBold',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=13,
        textColor=dark_charcoal
    )

    elements = []

    # Restaurant Header
    elements.append(Paragraph(restaurant.name.upper(), title_style))
    if restaurant.address:
        elements.append(Paragraph(f"Address: {restaurant.address}", restaurant_sub_style))
    if restaurant.phone or restaurant.email:
        elements.append(Paragraph(f"Phone: {restaurant.phone or 'N/A'} | Email: {restaurant.email or 'N/A'}", restaurant_sub_style))
    
    elements.append(Spacer(1, 15))
    elements.append(HRFlowable(width="100%", thickness=1.5, color=brand_orange, spaceBefore=5, spaceAfter=15))

    # Order Meta Table
    tbl_num = order.table.table_number if order.table else "Takeaway"
    cust_details = order.customer_name or "Guest Customer"
    if order.customer_phone:
        cust_details += f" ({order.customer_phone})"
    if getattr(order, 'customer_email', None):
        cust_details += f"<br/><font color='#64748B' size=8>{order.customer_email}</font>"

    meta_data = [
        [
            Paragraph(f"<b>Order Number:</b> {order.order_number}", cell_style),
            Paragraph(f"<b>Date:</b> {order.created_at.strftime('%Y-%m-%d %H:%M')}", cell_style)
        ],
        [
            Paragraph(f"<b>Table:</b> {tbl_num}", cell_style),
            Paragraph(f"<b>Customer:</b> {cust_details}", cell_style)
        ],
        [
            Paragraph(f"<b>Payment Status:</b> {order.payment_status.upper()}", cell_style),
            Paragraph(f"<b>Order Status:</b> {order.status.upper()}", cell_style)
        ]
    ]
    meta_table = Table(meta_data, colWidths=[270, 270])
    meta_table.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]))
    elements.append(meta_table)
    elements.append(Spacer(1, 15))

    # Items Table Header
    items_header = [
        Paragraph("<b>#</b>", cell_bold),
        Paragraph("<b>Item Description</b>", cell_bold),
        Paragraph("<b>Qty</b>", cell_bold),
        Paragraph("<b>Unit Price</b>", cell_bold),
        Paragraph("<b>Total</b>", cell_bold)
    ]
    
    table_rows = [items_header]
    
    curr = restaurant.currency_symbol or "₹"
    for i, item in enumerate(order.items, 1):
        desc = item.item_name
        if item.variant_name:
            desc += f" ({item.variant_name})"
        if item.spice_level:
            desc += f"<br/><font color='#64748B' size=8>Spice: {item.spice_level}</font>"
        if item.addons:
            addon_names = ", ".join([a.addon_name for a in item.addons])
            desc += f"<br/><font color='#64748B' size=8>Add-ons: {addon_names}</font>"
            
        table_rows.append([
            Paragraph(str(i), cell_style),
            Paragraph(desc, cell_style),
            Paragraph(str(item.quantity), cell_style),
            Paragraph(f"{curr}{item.unit_price:.2f}", cell_style),
            Paragraph(f"{curr}{item.subtotal:.2f}", cell_style),
        ])

    items_table = Table(table_rows, colWidths=[30, 260, 45, 95, 110])
    items_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#F8FAFC")),
        ('LINEBELOW', (0, 0), (-1, 0), 1.5, brand_orange),
        ('LINEBELOW', (0, 1), (-1, -1), 0.5, table_border),
        ('ALIGN', (2, 0), (4, -1), 'RIGHT'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    elements.append(items_table)
    elements.append(Spacer(1, 15))

    # Totals Summary Table
    totals_data = [
        [Paragraph("Subtotal:", cell_style), Paragraph(f"{curr}{order.subtotal:.2f}", cell_style)],
    ]
    if order.discount_amount and order.discount_amount > 0:
        totals_data.append([Paragraph("Discount:", cell_style), Paragraph(f"-{curr}{order.discount_amount:.2f}", cell_style)])
    if order.tax_amount and order.tax_amount > 0:
        totals_data.append([Paragraph("GST / Taxes:", cell_style), Paragraph(f"{curr}{order.tax_amount:.2f}", cell_style)])
    if order.service_charge and order.service_charge > 0:
        totals_data.append([Paragraph("Service Charge:", cell_style), Paragraph(f"{curr}{order.service_charge:.2f}", cell_style)])
    if order.tip_amount and order.tip_amount > 0:
        totals_data.append([Paragraph("Tip:", cell_style), Paragraph(f"{curr}{order.tip_amount:.2f}", cell_style)])
    
    totals_data.append([
        Paragraph("<b>Grand Total:</b>", cell_bold),
        Paragraph(f"<b>{curr}{order.total_amount:.2f}</b>", cell_bold)
    ])

    totals_table = Table(totals_data, colWidths=[150, 100])
    totals_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'RIGHT'),
        ('LINEABOVE', (0, -1), (-1, -1), 1, brand_orange),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
    ]))

    # Wrap totals aligned right
    aligned_totals = Table([[None, totals_table]], colWidths=[290, 250])
    elements.append(aligned_totals)
    elements.append(Spacer(1, 30))

    # Thank you footer
    footer_text = Paragraph(
        "<para align='center'><font color='#94A3B8' size=9>Thank you for dining with us! Hope to see you again soon.<br/>Powered by <b>SmartDine</b></font></para>",
        cell_style
    )
    elements.append(footer_text)

    doc.build(elements)
    buffer.seek(0)
    return buffer.getvalue()
