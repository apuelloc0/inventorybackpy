from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from .models import tablas, database
from .api import clientes, productos, auth, usuarios, contratos, abonos, documentos, reportes

app = FastAPI(title="Sistema de Inventario y Cobranzas API")

# --- MANEJADOR DE ERRORES DE VALIDACIÓN (DEBUG) ---
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    print(f"\n❌ Error de validación en {request.url}:")
    print(f"   Detalle: {exc.errors()}")
    print(f"   Cuerpo: {exc.body}\n")
    return JSONResponse(
        status_code=422,
        content={"detail": exc.errors(), "body": str(exc.body)},
    )

# Crear tablas en la base de datos (si no existen)
tablas.Base.metadata.create_all(bind=database.engine)

# Middlewares
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # O especifica el origen de tu frontend
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rutas de la API
app.include_router(clientes.router, prefix="/api/clientes", tags=["Clientes"])
app.include_router(productos.router, prefix="/api/productos", tags=["Productos"])
app.include_router(auth.router, prefix="/api/auth", tags=["Auth"])
app.include_router(usuarios.router, prefix="/api/usuarios", tags=["Usuarios"])
app.include_router(contratos.router, prefix="/api/contratos", tags=["Contratos"])
app.include_router(abonos.router, prefix="/api/abonos", tags=["Abonos"])
app.include_router(documentos.router, prefix="/api/documentos", tags=["Documentos"])
app.include_router(reportes.router, prefix="/api/reportes", tags=["Reportes"])