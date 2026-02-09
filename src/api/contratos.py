from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
from datetime import date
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

class ClienteSummary(BaseModel):
    id: int
    nombre: str
    cedula: str
    class Config:
        from_attributes = True

class ProductoSummary(BaseModel):
    id: int
    nombre: str
    sku: str
    class Config:
        from_attributes = True

class ContratoCreate(BaseModel):
    cliente_id: int
    producto_id: int
    monto_total: float
    cuotas: int
    frecuencia_pago: str
    fecha_inicio: date

class ContratoResponse(BaseModel):
    id: int
    cliente_id: int
    producto_id: int
    monto_total: float
    saldo_restante: float
    cuotas: int
    frecuencia_pago: str
    fecha_inicio: date
    estatus: str
    
    # Datos anidados para mostrar en la tabla del frontend
    cliente: Optional[ClienteSummary] = None
    producto: Optional[ProductoSummary] = None

    class Config:
        from_attributes = True

# Quitamos la barra "/" para que la ruta sea /api/contratos y no /api/contratos/
@router.post("", response_model=ContratoResponse, status_code=status.HTTP_201_CREATED)
def crear_contrato(contrato: ContratoCreate, db: Session = Depends(get_db), current_user: tablas.Usuario = Depends(get_current_user)):
    # Verificar si el producto está disponible
    producto = db.query(tablas.Producto).filter(tablas.Producto.id == contrato.producto_id).first()
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    if producto.estado != "disponible":
        raise HTTPException(status_code=400, detail="El producto ya ha sido vendido")

    # Verificar si el cliente existe
    if not db.query(tablas.Cliente).filter(tablas.Cliente.id == contrato.cliente_id).first():
        raise HTTPException(status_code=404, detail="Cliente no encontrado")

    nuevo_contrato = tablas.Contrato(
        **contrato.dict(),
        saldo_restante=contrato.monto_total,
        estatus="activo"
    )
    db.add(nuevo_contrato)
    
    # Marcar producto como vendido
    producto.estado = "vendido"
    
    db.commit()
    db.refresh(nuevo_contrato)
    return nuevo_contrato

@router.get("", response_model=List[ContratoResponse])
def listar_contratos(db: Session = Depends(get_db), current_user: tablas.Usuario = Depends(get_current_user)):
    return db.query(tablas.Contrato).all()