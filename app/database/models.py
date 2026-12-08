from sqlalchemy import Column, Integer, String, JSON
from app.database.connection import Base

class EquipmentModel(Base): #hérite de Base donc SQLAlchemy va crée la table
    __tablename__ = "equipments"

    id = Column(Integer, primary_key=True, index=True)

    name = Column(String, unique=True, nullable=False)
    ip_address = Column(String, nullable=False)
    os = Column(String, nullable=False)
    ssh_username = Column(String, nullable=True)
    ssh_password = Column(String, nullable=True)

    verification_commands = Column(JSON, default=dict)