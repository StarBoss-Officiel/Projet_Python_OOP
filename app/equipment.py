from dataclasses import dataclass
from app.verification import Verification
from pydantic import BaseModel

class EquipmentRequest(BaseModel):
    name: str
    ip_address: str
    os: str
    ssh_username: str = ""
    ssh_password: str = ""

type_os = ["Linux","Windows","Custom"]

@dataclass
class Equipment:
    name: str
    ip_address: str
    os: str
    verification: Verification
    ssh_username: str = ""
    ssh_password: str = ""
    status: bool = False
    response_time_ms: float | None = None

    def __post_init__(self):
        if self.os not in type_os:
            raise ValueError(f"Système d'exploitation invalide : {self.os}")

    def update_status(self, online: bool):
        self.status = online

    def is_online(self) -> bool:
        return self.status