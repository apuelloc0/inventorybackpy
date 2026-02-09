import sys
import os
from sqlalchemy import inspect

# Agregamos el directorio actual al path para poder importar src
sys.path.append(os.getcwd())

from src.models.database import engine

def check_tables():
    print(f"🔍 Conectando a la base de datos: {engine.url.database}...")
    try:
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        if tables:
            print("✅ Tablas encontradas en la base de datos:")
            for table in tables:
                print(f" - {table}")
        else:
            print("⚠️  No se encontraron tablas. ¿Ejecutaste el servidor?")
    except Exception as e:
        print(f"❌ Error al conectar: {e}")

if __name__ == "__main__":
    check_tables()