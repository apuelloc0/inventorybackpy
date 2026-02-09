from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Date, Enum as SqlEnum
from sqlalchemy.orm import relationship
from .database import Base
import datetime
import enum

# Definimos las opciones fijas (Enums) para evitar errores de escritura
class TipoProducto(str, enum.Enum):
    linea_blanca = "linea_blanca"
    linea_marron = "linea_marron"

class EstadoProducto(str, enum.Enum):
    disponible = "disponible"
    vendido = "vendido"

class EstatusContrato(str, enum.Enum):
    activo = "activo"
    pagado = "pagado"
    vencido = "vencido"

class RolUsuario(str, enum.Enum):
    admin = "admin"
    cobrador = "cobrador"

# --- TABLAS ---

class Usuario(Base):
    __tablename__ = "usuarios"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    email = Column(String, unique=True, index=True)
    password = Column(String) # Aquí guardaremos la contraseña encriptada
    role = Column(SqlEnum(RolUsuario), default=RolUsuario.cobrador)
    createdAt = Column(DateTime, default=datetime.datetime.utcnow)

class Cliente(Base):
    __tablename__ = "clientes"
    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String, index=True)
    cedula = Column(String, unique=True, index=True)
    telefono = Column(String)
    direccion = Column(String)
    createdAt = Column(DateTime, default=datetime.datetime.utcnow)
    
    # Relación: Un cliente puede tener muchos contratos
    contratos = relationship("Contrato", back_populates="cliente")

class Producto(Base):
    __tablename__ = "productos"
    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String, index=True)
    sku = Column(String, unique=True, index=True)
    tipo = Column(SqlEnum(TipoProducto))
    estado = Column(SqlEnum(EstadoProducto), default=EstadoProducto.disponible)
    createdAt = Column(DateTime, default=datetime.datetime.utcnow)

    # Relación: Un producto puede estar en un contrato (si se vende)
    contrato = relationship("Contrato", back_populates="producto", uselist=False)

class Contrato(Base):
    __tablename__ = "contratos"
    id = Column(Integer, primary_key=True, index=True)
    cliente_id = Column(Integer, ForeignKey("clientes.id"))
    producto_id = Column(Integer, ForeignKey("productos.id"))
    monto_total = Column(Float)
    cuotas = Column(Integer)
    frecuencia_pago = Column(String) # semanal/quincenal
    fecha_inicio = Column(Date)
    saldo_restante = Column(Float)
    estatus = Column(SqlEnum(EstatusContrato), default=EstatusContrato.activo)
    createdAt = Column(DateTime, default=datetime.datetime.utcnow)

    # Relaciones
    cliente = relationship("Cliente", back_populates="contratos")
    producto = relationship("Producto", back_populates="contrato")
    abonos = relationship("Abono", back_populates="contrato")

class Abono(Base):
    __tablename__ = "abonos"
    id = Column(Integer, primary_key=True, index=True)
    contrato_id = Column(Integer, ForeignKey("contratos.id"))
    monto_pagado = Column(Float)
    fecha_pago = Column(DateTime, default=datetime.datetime.utcnow)
    registrado_por = Column(Integer, ForeignKey("usuarios.id"))
    createdAt = Column(DateTime, default=datetime.datetime.utcnow)

    # Relaciones
    contrato = relationship("Contrato", back_populates="abonos")
    usuario = relationship("Usuario")
