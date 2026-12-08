from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
import os

os.makedirs("/app/data", exist_ok=True) # crée le dossier data si non existant

DATABASE_URL = "sqlite:////app/data/supervision.db" # /// = chemin SQL

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} #multithread
)

SessionLocal = sessionmaker( #session sans validation auto ni envoit automatique
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base() # utilise les classes comme modèle de donnée