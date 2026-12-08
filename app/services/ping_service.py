
import subprocess
import re
from app.equipment import Equipment

class PingService:
    def ping(self, ip_address: str) -> tuple[bool, float | None]:
        commande = ["ping", "-c", "1", "-W", "2", ip_address]

        try:
            result = subprocess.run(commande, capture_output=True, text=True, timeout=4) #récupération du texte
            #print(result)
            if result.returncode != 0: #si pas ateignable alors on retourne False et aucun temps
                return False, None

            match = re.search(r"time[=<]([\d.]+)\s*ms", result.stdout) # ex : 64 bytes from 8.8.8.8: icmp_seq=1 ttl=117 time=12.4 ms récupère 12.4

            if match:
                response_time = float(match.group(1))
            else:
                response_time = None

            return True, response_time

        except (subprocess.TimeoutExpired, OSError):
            return False, None

    def check_equipment(self, equipment: Equipment):
        status, response_time = self.ping(equipment.ip_address)

        equipment.update_status(status)
        equipment.response_time_ms = response_time

        return status

    def check_all(self, equipments: list[Equipment]):
        for equipment in equipments:
            self.check_equipment(equipment)
