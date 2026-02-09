from fastapi import APIRouter

router = APIRouter()

@router.get("/contrato/{id}/pdf")
def generar_pdf_contrato(id: int):
    # Aquí implementaremos la lógica de ReportLab o similar más adelante
    return {"message": "Generación de PDF pendiente de implementar", "contrato_id": id}