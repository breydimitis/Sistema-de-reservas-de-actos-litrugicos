# models.py
from sqlalchemy import Column, String, Integer, Text, ForeignKey, TIMESTAMP, Date
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship, declarative_base
import uuid
from datetime import datetime

Base = declarative_base()

# Tabla roles
class Rol(Base):
    __tablename__ = "roles"

    id_rol = Column(Integer, primary_key=True, autoincrement=True)
    nombre_rol = Column(String(50), unique=True, nullable=False)
    descripcion_rol = Column(Text)

    permisos = relationship("Permiso", secondary="roles_permisos", back_populates="roles")
    usuarios = relationship("Usuario", secondary="usuarios_roles", back_populates="roles")


# Tabla permisos
class Permiso(Base):
    __tablename__ = "permisos"

    id_permisos = Column(Integer, primary_key=True, autoincrement=True)
    nombre = Column(String(100), unique=True, nullable=False)
    descripcion = Column(Text)

    roles = relationship("Rol", secondary="roles_permisos", back_populates="permisos")


# Tabla intermedia roles_permisos
class RolPermiso(Base):
    __tablename__ = "roles_permisos"

    rol_id = Column(Integer, ForeignKey("roles.id_rol", ondelete="CASCADE"), primary_key=True)
    permiso_id = Column(Integer, ForeignKey("permisos.id_permisos", ondelete="CASCADE"), primary_key=True)


# Tabla usuarios
class Usuario(Base):
    __tablename__ = "usuarios"

    id_usuario = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    nombre_usuario = Column(String(80), unique=True, nullable=False)
    correo = Column(String(200), unique=True, nullable=False)
    clave_hash = Column(String(255), nullable=False)
    nombres = Column(String(120), nullable=False)
    apellidos = Column(String(120), nullable=False)
    telefono = Column(String(50))
    estado = Column(String(20), default="activo")
    creado_en = Column(TIMESTAMP, default=datetime.utcnow)
    actualizado_en = Column(TIMESTAMP, default=datetime.utcnow)

    perfil = relationship("PerfilUsuario", uselist=False, back_populates="usuario")
    roles = relationship("Rol", secondary="usuarios_roles", back_populates="usuarios")


# Tabla perfiles_usuarios
class PerfilUsuario(Base):
    __tablename__ = "perfiles_usuarios"

    usuario_id = Column(UUID(as_uuid=True), ForeignKey("usuarios.id_usuario", ondelete="CASCADE"), primary_key=True)
    fecha_nacimiento = Column(Date)
    genero = Column(String(20))
    direccion = Column(Text)
    codigo_miembro = Column(String(50), unique=True)
    notas = Column(Text)

    usuario = relationship("Usuario", back_populates="perfil")


# Tabla intermedia usuarios_roles
class UsuarioRol(Base):
    __tablename__ = "usuarios_roles"

    usuario_id = Column(UUID(as_uuid=True), ForeignKey("usuarios.id_usuario", ondelete="CASCADE"), primary_key=True)
    rol_id = Column(Integer, ForeignKey("roles.id_rol", ondelete="CASCADE"), primary_key=True)
    asignado_en = Column(TIMESTAMP, default=datetime.utcnow)

