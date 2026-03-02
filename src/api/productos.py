from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
from ..models import tablas
from ..models.database import SessionLocal
from ..middleware.auth_middleware import get_current_user

router = APIRouter()

# Dependencia para conectar a la BD
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Esquemas (Pydantic)
class ProductoBase(BaseModel):
    nombre: str
    sku: str
    tipo: str  # linea_blanca, linea_marron
    categoria: Optional[str] = None
    precio_referencia: Optional[float] = 0.0
    descripcion: Optional[str] = None
    estado: Optional[str] = "disponible"

class ProductoCreate(ProductoBase):
    pass

class ProductoResponse(ProductoBase):
    id: int
    class Config:
        from_attributes = True

# --- RUTAS ---

@router.get("/", response_model=List[ProductoResponse])
def listar_productos(
    q: Optional[str] = None, 
    tipo: Optional[str] = None, 
    estado: Optional[str] = None, 
    db: Session = Depends(get_db)
):
    query = db.query(tablas.Producto)
    if q:
        query = query.filter(
            (tablas.Producto.nombre.ilike(f"%{q}%")) | 
            (tablas.Producto.sku.ilike(f"%{q}%"))
        )
    if tipo:
        query = query.filter(tablas.Producto.tipo == tipo)
    if estado:
        query = query.filter(tablas.Producto.estado == estado)
        
    return query.all()

@router.post("/", response_model=ProductoResponse, status_code=status.HTTP_201_CREATED)
def crear_producto(producto: ProductoCreate, db: Session = Depends(get_db)):
    if db.query(tablas.Producto).filter(tablas.Producto.sku == producto.sku).first():
        raise HTTPException(status_code=400, detail="El SKU ya existe")
        
    nuevo_producto = tablas.Producto(**producto.dict())
    db.add(nuevo_producto)
    db.commit()
    db.refresh(nuevo_producto)
    return nuevo_producto

@router.put("/{id}/baja", response_model=ProductoResponse)
def dar_baja_producto(id: int, motivo: str, db: Session = Depends(get_db), current_user: tablas.Usuario = Depends(get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Solo administradores pueden dar de baja productos")
        
    producto = db.query(tablas.Producto).filter(tablas.Producto.id == id).first()
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
        
    if producto.estado != "disponible":
        raise HTTPException(status_code=400, detail="Solo se pueden dar de baja productos disponibles")
        
    producto.estado = "baja"
    producto.descripcion = f"{producto.descripcion or ''} | BAJA: {motivo}".strip()
    
    db.commit()
    db.refresh(producto)
    return producto