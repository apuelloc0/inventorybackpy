from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional
from pydantic import BaseModel
from datetime import date, datetime
from ..models import tablas
from ..models.database import SessionLocal

router = APIRouter()

# Dependencia para obtener la sesión de la base de datos
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# --- Schemas for nested data ---
class ProductoSummary(BaseModel):
    nombre: str
    sku: str
    class Config:
        from_attributes = True

class ContratoSummary(BaseModel):
    id: int
    monto_total: float
    saldo_restante: float
    estatus: str
    fecha_inicio: date
    producto: Optional[ProductoSummary] = None
    class Config:
        from_attributes = True


# --- Main Schemas ---
class ClienteBase(BaseModel):
    cedula: str
    nombre: str
    telefono: Optional[str] = None
    direccion: Optional[str] = None

class ClienteCreate(ClienteBase):
    pass

class ClienteResponse(ClienteBase):
    id: int
    createdAt: datetime
    contratos: List[ContratoSummary] = []
    class Config:
        from_attributes = True

@router.get("/", response_model=List[ClienteResponse])
def listar_clientes(q: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(tablas.Cliente).options(
        joinedload(tablas.Cliente.contratos).options(
            joinedload(tablas.Contrato.producto)
        )
    )
    if q:
        query = query.filter(
            (tablas.Cliente.nombre.ilike(f"%{q}%")) | (tablas.Cliente.cedula.ilike(f"%{q}%"))
        )
    
    clientes = query.all()
    return clientes

@router.get("/{id}", response_model=ClienteResponse)
def obtener_cliente(id: int, db: Session = Depends(get_db)):
    # Eager load contracts and their related products
    cliente = db.query(tablas.Cliente).options(
        joinedload(tablas.Cliente.contratos).options(
            joinedload(tablas.Contrato.producto)
        )
    ).filter(tablas.Cliente.id == id).first()
    
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    return cliente

@router.post("/", response_model=ClienteResponse, status_code=status.HTTP_201_CREATED)
def create_cliente(cliente: ClienteCreate, db: Session = Depends(get_db)):
    # Verificar si ya existe la cédula
    db_cliente = db.query(tablas.Cliente).filter(tablas.Cliente.cedula == cliente.cedula).first()
    if db_cliente:
        raise HTTPException(status_code=400, detail="Ya existe un cliente con esa cédula")
    
    # Crear nuevo cliente
    nuevo_cliente = tablas.Cliente(**cliente.dict())
    db.add(nuevo_cliente)
    db.commit()
    db.refresh(nuevo_cliente)
    return nuevo_cliente

@router.put("/{id}", response_model=ClienteResponse)
def update_cliente(id: int, cliente: ClienteCreate, db: Session = Depends(get_db)):
    db_cliente = db.query(tablas.Cliente).filter(tablas.Cliente.id == id).first()
    if not db_cliente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    
    if cliente.cedula != db_cliente.cedula:
        if db.query(tablas.Cliente).filter(tablas.Cliente.cedula == cliente.cedula).first():
            raise HTTPException(status_code=400, detail="Ya existe un cliente con esa cédula")

    update_data = cliente.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_cliente, key, value)

    db.add(db_cliente)
    db.commit()
    db.refresh(db_cliente)
    return db_cliente