# Backend - Sistema de Inventario y Cobranzas

API REST desarrollada en Python con FastAPI y PostgreSQL.

## 🛠️ Stack Tecnológico
- **Lenguaje:** Python
- **Framework:** FastAPI
- **Base de Datos:** PostgreSQL
- **ORM:** SQLAlchemy
- **Cliente SQL:** [DBeaver](https://dbeaver.io/) (Gratuito y universal)

## 🚀 Guía de Inicio Rápido

### 1. Instalación
Abre la terminal en esta carpeta, crea y activa un entorno virtual:
```bash
# En Windows:
python -m venv venv
.\venv\Scripts\activate

# Instala las dependencias
pip install -r requirements.txt
```

### 2. Configuración de Base de Datos
Crea un archivo llamado `.env` en esta carpeta (no se sube al repo por seguridad) y pega tus credenciales de PostgreSQL:

```env
DB_DIALECT=postgres
DB_NAME=sistema_inventario_db
DB_USER=postgres
DB_PASSWORD=TU_CONTRASEÑA_AQUI
DB_HOST=127.0.0.1
PORT=3000
```

### 3. Ejecución
```bash
uvicorn src.main:app --reload
```