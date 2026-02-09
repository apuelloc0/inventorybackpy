from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from pydantic import BaseModel
from ..models import tablas
from ..models.database import SessionLocal
from ..services import auth
from ..middleware.auth_middleware import get_current_user

router = APIRouter()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class UsuarioBase(BaseModel):
    username: str
    email: str
    role: str = "cobrador"

class UsuarioCreate(UsuarioBase):
    password: str

class UsuarioResponse(UsuarioBase):
    id: int
    class Config:
        from_attributes = True

@router.post("/", response_model=UsuarioResponse, status_code=status.HTTP_201_CREATED)
def crear_usuario(usuario: UsuarioCreate, db: Session = Depends(get_db), current_user: tablas.Usuario = Depends(get_current_user)):
    # Solo el admin puede crear nuevos usuarios
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="No tienes permisos para crear usuarios")

    db_user = db.query(tablas.Usuario).filter(tablas.Usuario.username == usuario.username).first()
    if db_user:
        raise HTTPException(status_code=400, detail="El nombre de usuario ya existe")
    
    hashed_password = auth.get_password_hash(usuario.password)
    nuevo_usuario = tablas.Usuario(
        username=usuario.username,
        email=usuario.email,
        password=hashed_password,
        role=usuario.role
    )
    db.add(nuevo_usuario)
    db.commit()
    db.refresh(nuevo_usuario)
    return nuevo_usuario

@router.get("/", response_model=List[UsuarioResponse])
def listar_usuarios(db: Session = Depends(get_db), current_user: tablas.Usuario = Depends(get_current_user)):
    return db.query(tablas.Usuario).all()