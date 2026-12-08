# Projet_Python_OOP
Projet d'Esteban pour le OOP Python.

# Supervision & Administration d'Infrastructure

Application Python de supervision et d'administration d'infrastructures informatiques. Elle permet de gérer des équipements réseau et systèmes, de surveiller leur disponibilité et leurs ressources, de centraliser les alertes et de générer des rapports.

| Technologie    | Utilisation                                    |
| -------------- | ---------------------------------------------- |
| Python         | Développement orienté objet                    |
| FastAPI        | Création d'une API REST                        |
| Pydantic       | Validation des données                         |
| SQLite/SQLAlchemy         | Stockage des données                           |
| Paramiko       | Connexions et commandes SSH                    |
| SNMP           | Supervision des équipements réseau             |
| asyncio        | Exécution asynchrone des tâches de supervision |
| JWT            | Authentification et sécurisation de l'API      |
| Git            | Gestion des versions                           |
| Docker         | Conteneurisation                               |
| Docker Compose | Déploiement de l'application                   |

Pour faire les tests : 
'''sudo docker compose up -d --build````

Allez sur le navigateur : 
```http://localhost:8000/docs```

Tests : 

```sudo docker exec -it supervision-api bash```
```python -m pytest -v```