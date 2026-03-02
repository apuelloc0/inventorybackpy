from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime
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

class AbonoCreate(BaseModel):
    contrato_id: int
    monto_pagado: float

class AbonoResponse(BaseModel):
    id: int
    contrato_id: int
    monto_pagado: float
    fecha_pago: datetime
    class Config:
        from_attributes = True

@router.get("", response_model=List[AbonoResponse])
def listar_abonos(db: Session = Depends(get_db), current_user: tablas.Usuario = Depends(get_current_user)):
    return db.query(tablas.Abono).all()

@router.post("", response_model=AbonoResponse, status_code=status.HTTP_201_CREATED)
def registrar_abono(abono: AbonoCreate, db: Session = Depends(get_db), current_user: tablas.Usuario = Depends(get_current_user)):
    contrato = db.query(tablas.Contrato).filter(tablas.Contrato.id == abono.contrato_id).first()
    if not contrato:
        raise HTTPException(status_code=404, detail="Contrato no encontrado")
    
    if abono.monto_pagado > contrato.saldo_restante:
        raise HTTPException(status_code=400, detail="El monto excede el saldo restante")

    nuevo_abono = tablas.Abono(
        contrato_id=abono.contrato_id,
        monto_pagado=abono.monto_pagado,
        registrado_por=current_user.id
    )
    db.add(nuevo_abono)
    
    # Actualizar saldo del contrato
    contrato.saldo_restante -= abono.monto_pagado
    if contrato.saldo_restante <= 0:
        contrato.estatus = "pagado"
        contrato.saldo_restante = 0
        
    db.commit()
    db.refresh(nuevo_abono)
    return nuevo_abono