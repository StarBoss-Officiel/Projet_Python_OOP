import subprocess
from app.equipment import Equipment

class PingService:
    def ping(self, ip_address: str) -> bool:
        commande = ["ping", "-n", "1", "-w", "2000", ip_address]

        try:
            result = subprocess.run(commande, capture_output=True,timeout=4) # capture output permet de mettre dans la variable au lieu du terminal
            #print(result)
            return result.returncode == 0
        except (subprocess.TimeoutExpired, OSError):
            return False

    def check_equipment(self, equipment: Equipment):
        status = self.ping(equipment.ip_address)
        equipment.update_status(status)
        return status

    def check_all(self, equipments: list[Equipment]):
        for equipment in equipments:
            self.check_equipment(equipment)
