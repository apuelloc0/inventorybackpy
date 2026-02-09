from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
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

# Esquemas Pydantic para validación de datos
class ClienteBase(BaseModel):
    cedula: str
    nombre: str
    telefono: Optional[str] = None
    direccion: Optional[str] = None

class ClienteCreate(ClienteBase):
    pass

class ClienteResponse(ClienteBase):
    id: int
    class Config:
        from_attributes = True

@router.get("/", response_model=List[ClienteResponse])
def listar_clientes(q: Optional[str] = None, db: Session = Depends(get_db)):
    if q:
        # Búsqueda insensible a mayúsculas/minúsculas
        clientes = db.query(tablas.Cliente).filter(
            (tablas.Cliente.nombre.ilike(f"%{q}%")) | (tablas.Cliente.cedula.ilike(f"%{q}%"))
        ).all()
    else:
        clientes = db.query(tablas.Cliente).all()
    return clientes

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