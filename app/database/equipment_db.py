from app.equipment import Equipment
from app.verification import Verification
from app.database.models import EquipmentModel

def load_equipment(row): # SQLite -> python
    verification = Verification()

    for name, command in (row.verification_commands).items():
        verification.add_command(row.os, name, command)

    return Equipment(
        name=row.name,
        ip_address=row.ip_address,
        os=row.os,
        verification=verification,
        ssh_username=row.ssh_username or "",
        ssh_password=row.ssh_password or ""
    )

def save_equipment(db, equipment): # Python -> SQLite
    db_equipment = EquipmentModel(
        name=equipment.name,
        ip_address=equipment.ip_address,
        os=equipment.os,
        ssh_username=equipment.ssh_username,
        ssh_password=equipment.ssh_password,
        verification_commands=equipment.verification.get_commands(equipment.os)
    )

    db.add(db_equipment)
    db.commit()
    db.refresh(db_equipment)

    return db_equipment