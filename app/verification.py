from pydantic import BaseModel

class VerificationRequest(BaseModel):
    name: str
    command: str

class Verification:
    def __init__(self):
        self.commands = {
            "Linux": {
                "cpu": "top -bn1",
                "ram": "free -m",
                "disk": "df -h"
            },
            "Windows": {
                "cpu": "Get-CimInstance Win32_Processor | Select-Object LoadPercentage",
                "ram": "Get-CimInstance Win32_OperatingSystem | Select-Object TotalVisibleMemorySize,FreePhysicalMemory",
                "disk": "Get-CimInstance Win32_LogicalDisk -Filter \"DriveType=3\" | Select-Object DeviceID,Size,FreeSpace"
            }
        }

    def get_commands(self, os):
        if os in self.commands:
            return self.commands[os]
        else:
            return {}

    def add_command(self, os, name, command):
        if not os in self.commands:
            self.commands[os] = {}
        self.commands[os][name] = command

    def remove_command(self, os, name):
        if os in self.commands and name in self.commands[os]:
            del self.commands[os][name]