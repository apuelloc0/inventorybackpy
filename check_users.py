import sys
import os

# Agregamos el directorio actual al path para poder importar src
sys.path.append(os.getcwd())

from src.models.database import SessionLocal
from src.models.tablas import Usuario

def verificar_usuarios():
    print("🔍 Consultando usuarios en la base de datos...")
    db = SessionLocal()
    try:
        usuarios = db.query(Usuario).all()
        if usuarios:
            print(f"✅ Se encontraron {len(usuarios)} usuarios:")
            for u in usuarios:
                print(f"   - ID: {u.id} | Usuario: {u.username} | Email: {u.email} | Rol: {u.role}")
        else:
            print("⚠️  La tabla de usuarios está vacía.")
    except Exception as e:
        print(f"❌ Error al conectar: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    verificar_usuarios()
