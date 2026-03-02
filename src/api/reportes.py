from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func
from datetime import date, timedelta
from typing import List
from pydantic import BaseModel
from ..models import tablas
from ..models.database import SessionLocal
from ..middleware.auth_middleware import get_current_user
import io

router = APIRouter()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Esquemas de respuesta
class DashboardStats(BaseModel):
    total_clientes: int
    contratos_activos: int
    recaudado_hoy: float
    saldo_pendiente_total: float

class ReporteRecaudacion(BaseModel):
    fecha: date
    total: float
    transacciones: int

@router.get("/dashboard", response_model=DashboardStats)
def get_dashboard_stats(db: Session = Depends(get_db), current_user: tablas.Usuario = Depends(get_current_user)):
    # Verificar permisos de administrador
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Acceso denegado: Solo administradores")

    # 1. Total Clientes
    total_clientes = db.query(tablas.Cliente).count()
    
    # 2. Contratos Activos
    contratos_activos = db.query(tablas.Contrato).filter(tablas.Contrato.estatus == "activo").count()
    
    # 3. Recaudado Hoy (Suma de abonos con fecha de hoy)
    hoy = date.today()
    recaudado_hoy = db.query(func.sum(tablas.Abono.monto_pagado)).filter(
        func.date(tablas.Abono.fecha_pago) == hoy
    ).scalar() or 0.0
    
    # 4. Saldo Pendiente Total (Dinero en la calle)
    saldo_pendiente = db.query(func.sum(tablas.Contrato.saldo_restante)).filter(
        tablas.Contrato.estatus == "activo"
    ).scalar() or 0.0

    return {
        "total_clientes": total_clientes,
        "contratos_activos": contratos_activos,
        "recaudado_hoy": recaudado_hoy,
        "saldo_pendiente_total": saldo_pendiente
    }

@router.get("/recaudacion", response_model=List[ReporteRecaudacion])
def get_recaudacion_diaria(db: Session = Depends(get_db), current_user: tablas.Usuario = Depends(get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Acceso denegado")

    # Agrupar abonos por fecha (últimos 30 días con actividad)
    resultados = db.query(
        func.date(tablas.Abono.fecha_pago).label('fecha'),
        func.sum(tablas.Abono.monto_pagado).label('total'),
        func.count(tablas.Abono.id).label('transacciones')
    ).group_by(func.date(tablas.Abono.fecha_pago))\
     .order_by(func.date(tablas.Abono.fecha_pago).desc())\
     .limit(30).all()
    
    return [{"fecha": r.fecha, "total": r.total, "transacciones": r.transacciones} for r in resultados]

@router.get("/inventario/pdf")
def reporte_inventario_pdf(db: Session = Depends(get_db), current_user: tablas.Usuario = Depends(get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Acceso denegado")
    
    productos = db.query(tablas.Producto).options(
        joinedload(tablas.Producto.contrato).joinedload(tablas.Contrato.cliente)
    ).all()
    
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    elements = []
    styles = getSampleStyleSheet()
    
    # Título
    elements.append(Paragraph("Reporte de Inventario General", styles['Title']))
    elements.append(Spacer(1, 12))
    
    # Datos de la tabla
    data = [["SKU", "Nombre", "Tipo", "Estado", "Cliente", "Precio"]]
    for p in productos:
        cliente_nombre = "-"
        if p.estado == "vendido" and p.contrato and p.contrato.cliente:
            cliente_nombre = p.contrato.cliente.nombre
        elif p.estado == "baja":
            cliente_nombre = "BAJA"

        data.append([
            p.sku, 
            p.nombre[:25], # Truncar nombre si es muy largo
            p.tipo, 
            p.estado, 
            cliente_nombre[:20],
            f"${p.precio_referencia:,.2f}"
        ])
        
    table = Table(data)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
    ]))
    
    elements.append(table)
    doc.build(elements)
    
    buffer.seek(0)
    return StreamingResponse(
        buffer, 
        media_type="application/pdf", 
        headers={"Content-Disposition": "attachment; filename=inventario.pdf"}
    )

@router.get("/financiero/pdf")
def reporte_financiero_pdf(db: Session = Depends(get_db), current_user: tablas.Usuario = Depends(get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Acceso denegado")
    
    # Calcular totales
    hoy = date.today()
    inicio_semana = hoy - timedelta(days=hoy.weekday())
    inicio_mes = hoy.replace(day=1)
    
    abonos = db.query(tablas.Abono).options(
        joinedload(tablas.Abono.contrato).joinedload(tablas.Contrato.cliente),
        joinedload(tablas.Abono.contrato).joinedload(tablas.Contrato.producto)
    ).order_by(tablas.Abono.fecha_pago.desc()).all()
    
    total_hoy = sum(a.monto_pagado for a in abonos if a.fecha_pago.date() == hoy)
    total_semana = sum(a.monto_pagado for a in abonos if a.fecha_pago.date() >= inicio_semana)
    total_mes = sum(a.monto_pagado for a in abonos if a.fecha_pago.date() >= inicio_mes)
    
    # Crear PDF
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    elements = []
    styles = getSampleStyleSheet()
    
    # Título
    elements.append(Paragraph(f"Reporte Financiero - {hoy.strftime('%d/%m/%Y')}", styles['Title']))
    elements.append(Spacer(1, 20))
    
    # Resumen
    elements.append(Paragraph("Resumen de Recaudación", styles['Heading2']))
    data_resumen = [
        ["Período", "Monto"],
        ["Hoy", f"${total_hoy:,.2f}"],
        ["Esta Semana", f"${total_semana:,.2f}"],
        ["Este Mes", f"${total_mes:,.2f}"],
    ]
    t_resumen = Table(data_resumen, colWidths=[200, 100])
    t_resumen.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
    ]))
    elements.append(t_resumen)
    elements.append(Spacer(1, 20))
    
    # Detalle de Cobros de Hoy
    elements.append(Paragraph("Detalle de Cobros de Hoy", styles['Heading2']))
    
    data_detalle = [["Hora", "Cliente", "Producto", "Monto"]]
    abonos_hoy = [a for a in abonos if a.fecha_pago.date() == hoy]
    
    if not abonos_hoy:
        data_detalle.append(["-", "No hay cobros registrados hoy", "-", "-"])
    else:
        for a in abonos_hoy:
            cliente = a.contrato.cliente.nombre if a.contrato and a.contrato.cliente else "Desconocido"
            producto = a.contrato.producto.nombre if a.contrato and a.contrato.producto else "Desconocido"
            data_detalle.append([
                a.fecha_pago.strftime("%H:%M"),
                cliente[:25],
                producto[:20],
                f"${a.monto_pagado:,.2f}"
            ])

    t_detalle = Table(data_detalle, colWidths=[50, 180, 150, 80])
    t_detalle.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
    ]))
    elements.append(t_detalle)

    doc.build(elements)
    buffer.seek(0)
    
    return StreamingResponse(
        buffer, 
        media_type="application/pdf", 
        headers={"Content-Disposition": "attachment; filename=reporte_financiero.pdf"}
    )