import sys
import os
from passlib.context import CryptContext

# Agregamos el directorio actual al path para poder importar src
sys.path.append(os.getcwd())

from src.models.database import SessionLocal
from src.models.tablas import Usuario, RolUsuario

# Configuración para encriptar contraseñas
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def crear_usuario_admin():
    db = SessionLocal()
    try:
        # Verificar si ya existe
        if db.query(Usuario).filter(Usuario.username == "admin").first():
            print("⚠️  El usuario 'admin' ya existe.")
            return

        nuevo_admin = Usuario(
            username="admin",
            email="admin@sistema.com",
            password=pwd_context.hash("123456"), # Contraseña encriptada
            role=RolUsuario.admin
        )
        db.add(nuevo_admin)
        db.commit()
        print("✅ Usuario creado exitosamente:\n   Usuario: admin\n   Clave: 123456")
    except Exception as e:
        print(f"❌ Error al crear usuario: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    crear_usuario_admin()