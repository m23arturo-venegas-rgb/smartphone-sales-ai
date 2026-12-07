# PostgreSQL — alternativas de instalación (pendiente de decisión)

PostgreSQL **no se instaló** (condición del usuario). La arquitectura ya está preparada:
- SQLAlchemy 2.0 + driver `psycopg` 3 instalado en `.venv`;
- migraciones Alembic (`backend/alembic/versions/0001_esquema_inicial.py`) validadas en SQLite;
- basta cambiar `DATABASE_URL` en `.env`:
  `postgresql+psycopg://smartphone_app:<contraseña>@localhost:5432/smartphone_sales`
- en `APP_ENV=production` la aplicación **rechaza** SQLite y exige PostgreSQL.

Diagnóstico del equipo: Windows 11, sin `psql`, sin Docker; Laragon instalado (incluye MySQL, no PostgreSQL).

| # | Alternativa | Pasos | Ventajas | Desventajas |
|---|---|---|---|---|
| 1 | **PostgreSQL solo en EC2** (recomendada para el despliegue) | `infrastructure/deployment/setup_ubuntu.sh` lo instala con `apt`, crea rol y BD con contraseña aleatoria y escucha solo en localhost | Igual a producción; sin cambios en el equipo local; costo incluido en la instancia | Requiere aprobar el despliegue en AWS |
| 2 | Instalador oficial EDB para Windows | Descargar PostgreSQL 16/17 de postgresql.org → instalar servicio → crear rol y BD → `alembic upgrade head` | Nativo, con pgAdmin | Servicio permanente en Windows; contraseña de superusuario que administrar |
| 3 | PostgreSQL portátil en Laragon | Añadir binarios de PostgreSQL a `C:\laragon\bin\postgresql` y activarlo desde el menú de Laragon | Se enciende/apaga junto con el entorno de desarrollo | Configuración manual; menos documentado |
| 4 | Docker Desktop | `docker run -d -p 127.0.0.1:5432:5432 -e POSTGRES_PASSWORD=... postgres:16` | Aislado y desechable | Requiere instalar Docker Desktop (WSL2) |
| 5 | Amazon RDS for PostgreSQL | Instancia `db.t4g.micro` privada | Administrado | Costo adicional (≈ 0.016 USD/h + almacenamiento); permisos de AWS Academy por verificar; más complejo para el alcance |

Recomendación: **seguir con SQLite en desarrollo local** (ya funciona y está probado) y usar la **alternativa 1**
en EC2. Si se requiere probar PostgreSQL localmente antes del despliegue, la **alternativa 2** es la más directa.

Verificación tras instalar (cualquier alternativa):
```bash
python -c "from backend.app.database.session import get_engine, check_connection; print(check_connection(get_engine()))"
alembic upgrade head
python scripts/load_database.py --source demo
pytest
```
