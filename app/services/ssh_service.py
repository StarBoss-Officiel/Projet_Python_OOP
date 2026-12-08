import paramiko

class SSHService:
    def connect(self, equipment): #création du client
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        client.connect(
            hostname=equipment.ip_address,
            username=equipment.ssh_username,
            password=equipment.ssh_password,
            timeout=8
        )
        return client

    def execute(self, equipment, command):
        client = self.connect(equipment)
        try:
            stdin, stdout, stderr = client.exec_command(command)
            output = stdout.read().decode(errors="replace")
            error = stderr.read().decode(errors="replace")
            status = stdout.channel.recv_exit_status()

            return status, output, error
        finally: #toujours executé
            client.close()