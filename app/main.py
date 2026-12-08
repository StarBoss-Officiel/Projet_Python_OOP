from fastapi import FastAPI, HTTPException
from contextlib import asynccontextmanager #permet de gérer les ressources
from app.equipment import Equipment, EquipmentRequest
from app.services.ping_service import PingService
from app.verification import Verification, VerificationRequest
from app.services.ssh_service import SSHService
from app.database.connection import SessionLocal
from app.database.init_db import init_db
from app.database.equipment_db import load_equipment, save_equipment
from app.database.models import EquipmentModel
import asyncio

verification_linux = Verification()
verification_linux.add_command("Linux", "cpu", "top -bn1")
verification_linux.add_command("Linux", "ram", "free -m")
verification_linux.add_command("Linux", "disk", "df -h")

verification_windows = Verification()
verification_windows.add_command("Windows", "cpu", "Get-CimInstance Win32_Processor")
verification_windows.add_command("Windows", "ram", "Get-CimInstance Win32_OperatingSystem")
verification_windows.add_command("Windows", "disk", "Get-CimInstance Win32_LogicalDisk")

exemples = [
    Equipment("Google", "8.8.8.8", "Custom", Verification()),
    Equipment("Cloudflare", "1.1.1.1", "Custom", Verification()),
    Equipment("Serveur local", "192.168.1.100", "Linux", verification_linux,
              ssh_username="user", ssh_password="bonjour"),
    Equipment("PC Windows", "192.168.1.101", "Windows", verification_windows,
              ssh_username="user", ssh_password="bonjour")
]

def load_equipments():
    db = SessionLocal()

    try:
        rows = db.query(EquipmentModel).all()

        if not rows: #si db vide on met les exemples
            for equipment in exemples:
                save_equipment(db, equipment)
            rows = db.query(EquipmentModel).all() #actualise la récupération de la db

        for row in rows:
            equipments.append(load_equipment(row))
    finally:
        db.close()

equipments = []
ping_service = PingService()
ssh_service = SSHService()

async def monitoring_loop():
    while True:
        await asyncio.to_thread(ping_service.check_all, equipments) #impossible de gather car subprocess est bloquant, donc thread a part

        for equipment in equipments:
            print(equipment.name, equipment.is_online())

        await asyncio.sleep(60)

#gestion démarrage et arrêt de fastapi
@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db() # init de la db
    load_equipments() # charge les données dans equipements

    task = asyncio.create_task(monitoring_loop()) #au démarrage on lance en async le thread de verif toute les minutes
    yield #laisse le fonctionnement de fastapi
    task.cancel()

    try:
        await task #attente de la fin
    except asyncio.CancelledError:
        pass

app = FastAPI(title="Supervision API", lifespan=lifespan)

@app.get("/")
def home():
    return {"message": "API de supervision"}

@app.get("/equipments")
def get_equipments():
    result = []

    for equipment in equipments:
        data = {
            "name": equipment.name,
            "ip_address": equipment.ip_address,
            "os": equipment.os,
            "status": equipment.is_online()
        }
        result.append(data)
    return result

@app.post("/equipments/check")
def check_equipments():
    ping_service.check_all(equipments)
    result = []

    for equipment in equipments:
        data = {
            "name": equipment.name,
            "ip_address": equipment.ip_address,
            "status": equipment.is_online()
        }
        result.append(data)
    return result


@app.post("/equipments/{equipment_name}/check")
def check_equipment(equipment_name: str):
    for equipment in equipments:
        if equipment.name == equipment_name:
            status = ping_service.check_equipment(equipment)

            return {
                "name": equipment.name,
                "ip_address": equipment.ip_address,
                "status": status
            }

    raise HTTPException(status_code=404,detail="Equipement introuvable")

@app.get("/equipments/{equipment_name}/verification")
def get_verifications(equipment_name: str):
    for equipment in equipments:
        if equipment.name == equipment_name:
            return {
                "equipment": equipment.name,
                "commands": equipment.verification.get_commands(equipment.os)
            }

    raise HTTPException(status_code=404, detail="Equipement introuvable")

@app.post("/equipments")
def add_equipment(data: EquipmentRequest):
    for equipment in equipments:
        if equipment.name == data.name:
            raise HTTPException(status_code=409, detail="Equipement déjà existant")

    verification = Verification()

    try:
        new_equipment = Equipment(
            data.name,
            data.ip_address,
            data.os,
            verification,
            data.ssh_username,
            data.ssh_password
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    db = SessionLocal()
    try:
        save_equipment(db, new_equipment)
        equipments.append(new_equipment)
    except Exception:
        db.rollback()
        raise HTTPException(status_code=500, detail="Erreur lors de l'enregistrement")
    finally:
        db.close()

    return {
        "message": "Equipement ajouté",
        "name": new_equipment.name
    }

@app.get("/equipments/{equipment_name}")
def get_equipment(equipment_name: str):
    for equipment in equipments:
        if equipment.name == equipment_name:
            return {
                "name": equipment.name,
                "ip_address": equipment.ip_address,
                "os": equipment.os,
                "status": equipment.is_online()
            }

    raise HTTPException(status_code=404, detail="Equipement introuvable")

@app.put("/equipments/{equipment_name}")
def update_equipment(equipment_name: str, data: EquipmentRequest):
    for equipment in equipments:
        if equipment.name == equipment_name:
            for other in equipments:
                if other.name == data.name and other is not equipment:
                    raise HTTPException(status_code=409, detail="Nom déjà utilisé")

            if data.os not in ["Linux", "Windows", "Custom"]:
                raise HTTPException(status_code=422, detail="OS invalide")

            db = SessionLocal()
            try:
                row = db.query(EquipmentModel).filter(EquipmentModel.name == equipment_name).first() #cherche dans la base du premier élément qui a ce nom

                if row is None:
                    raise HTTPException(status_code=404, detail="Equipement introuvable dans SQLite")

                row.name = data.name
                row.ip_address = data.ip_address
                row.os = data.os
                row.ssh_username = data.ssh_username
                row.ssh_password = data.ssh_password

                db.commit()

                equipment.name = data.name
                equipment.ip_address = data.ip_address
                equipment.os = data.os
                equipment.ssh_username = data.ssh_username
                equipment.ssh_password = data.ssh_password

            finally:
                db.close()

            return {"message": "Equipement modifié"}

    raise HTTPException(status_code=404, detail="Equipement introuvable")

@app.delete("/equipments/{equipment_name}")
def delete_equipment(equipment_name: str):
    for equipment in equipments:
        if equipment.name == equipment_name:

            db = SessionLocal()
            try:
                row = db.query(EquipmentModel).filter(EquipmentModel.name == equipment_name).first()
                if row is not None:
                    db.delete(row)
                    db.commit()
                
                equipments.remove(equipment)

            finally:
                db.close()

            return {"message": "Equipement supprimé"}

    raise HTTPException(status_code=404, detail="Equipement introuvable")

@app.post("/equipments/{equipment_name}/verification")
def add_verification(equipment_name: str, data: VerificationRequest):
    for equipment in equipments:
        if equipment.name == equipment_name:

            db = SessionLocal()
            try:
                equipment.verification.add_command(
                    equipment.os,
                    data.name,
                    data.command
                )

                row = db.query(EquipmentModel).filter(EquipmentModel.name == equipment_name).first()

                if row is not None:
                    row.verification_commands = equipment.verification.get_commands(equipment.os)
                    db.commit()

            finally:
                db.close()

            return {
                "message": "Commande ajoutée",
                "name": data.name,
                "command": data.command
            }

    raise HTTPException(status_code=404, detail="Equipement introuvable")

@app.delete("/equipments/{equipment_name}/verification/{command_name}")
def delete_verification(equipment_name: str, command_name: str):
    for equipment in equipments:
        if equipment.name == equipment_name:

            commands = equipment.verification.get_commands(equipment.os)

            if command_name not in commands:
                raise HTTPException(status_code=404, detail="Commande introuvable")

            db = SessionLocal()
            try:
                equipment.verification.remove_command(equipment.os, command_name)

                row = db.query(EquipmentModel).filter(EquipmentModel.name == equipment_name).first()

                if row is not None:
                    row.verification_commands = equipment.verification.get_commands(equipment.os)
                    db.commit()

            finally:
                db.close()

            return {
                "message": "Commande supprimée",
                "name": command_name
            }

    raise HTTPException(status_code=404, detail="Equipement introuvable")

@app.get("/equipments/{equipment_name}/system")
def check_system(equipment_name: str):
    for equipment in equipments:
        if equipment.name == equipment_name:
            if not equipment.is_online():
                raise HTTPException(status_code=400, detail="Equipement hors ligne")

            commands = equipment.verification.get_commands(equipment.os)
            results = {}

            for name, command in commands.items():
                status, output, error = ssh_service.execute(equipment, command)

                results[name] = {"status": status, "output": output, "error": error}
            return {"equipment": equipment.name, "results": results}

    raise HTTPException(status_code=404, detail="Equipement introuvable")