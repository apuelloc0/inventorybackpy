from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import or_
from sqlalchemy.orm import Session
from ..models import database, tablas
from ..services import auth
from ..middleware.auth_middleware import get_current_user
from pydantic import BaseModel

router = APIRouter()

def get_db():
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()

class UsuarioRegistro(BaseModel):
    username: str
    email: str
    password: str

@router.post("/login")
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    # Buscamos por username O por email
    user = db.query(tablas.Usuario).filter(
        or_(
            tablas.Usuario.username == form_data.username,
            tablas.Usuario.email == form_data.username
        )
    ).first()

    if not user or not auth.verify_password(form_data.password, user.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario o contraseña incorrectos",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token = auth.create_access_token(data={"sub": user.username})
    return {
        "access_token": access_token, 
        "token_type": "bearer", 
        "user": {
            "id": str(user.id),
            "nombre": user.username,
            "email": user.email,
            "rol": user.role
        }
    }

@router.post("/registro", status_code=status.HTTP_201_CREATED)
def registrar_usuario(usuario: UsuarioRegistro, db: Session = Depends(get_db)):
    # Verificar si el usuario ya existe
    if db.query(tablas.Usuario).filter(
        or_(
            tablas.Usuario.username == usuario.username,
            tablas.Usuario.email == usuario.email
        )
    ).first():
        raise HTTPException(status_code=400, detail="El usuario o email ya existe")

    # Verificar si es el primer usuario (será admin)
    is_first_user = db.query(tablas.Usuario).count() == 0
    role = "admin" if is_first_user else "cobrador"

    hashed_password = auth.get_password_hash(usuario.password)
    
    nuevo_usuario = tablas.Usuario(
        username=usuario.username,
        email=usuario.email,
        password=hashed_password,
        role=role
    )
    db.add(nuevo_usuario)
    db.commit()
    db.refresh(nuevo_usuario)
    return {"message": "Usuario creado exitosamente", "role": role}

@router.get("/verify")
def verify_session(current_user: tablas.Usuario = Depends(get_current_user)):
    # Si el token es válido y el usuario existe, llega aquí.
    return {"valid": True, "role": current_user.role}