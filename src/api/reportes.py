from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import date
from typing import List
from pydantic import BaseModel
from ..models import tablas
from ..models.database import SessionLocal
from ..middleware.auth_middleware import get_current_user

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