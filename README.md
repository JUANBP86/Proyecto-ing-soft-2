# PoliRestaurante — Sistema de Gestión de Pedidos

## Stack
- **Backend:** Python 3.11 + Flask
- **Frontend:** HTML + Bootstrap 5 + Bootstrap Icons
- **Base de datos:** PostgreSQL 14+
- **ORM:** SQLAlchemy
- **Direcciones de cliente:** se solicita la residencia al registrarse y pueden guardarse varias desde "Mis direcciones".

## Estructura del proyecto

```
Proyecto/
├── app/
│   ├── __init__.py              # Factory de la app Flask
│   ├── config.py                # Configuración (lee .env)
│   ├── extensions.py            # SQLAlchemy + LoginManager
│   ├── models/                  # Modelos de la BD (roles separados)
│   │   ├── usuario.py           # Base abstracta para todos los roles
│   │   ├── administrador.py     # Rol Administrador
│   │   ├── mesero.py            # Rol Mesero
│   │   ├── cocina.py            # Rol Cocina
│   │   ├── cliente.py           # Rol Cliente
│   │   ├── direccion_cliente.py # Direcciones guardadas por cliente
│   │   ├── mesa.py
│   │   ├── categoria.py
│   │   ├── producto.py
│   │   ├── pedido.py
│   │   ├── pedido_mesa.py       # Relación N:M entre Pedido y Mesa
│   │   ├── detalle_pedido.py
│   │   ├── domicilio.py         # Para pedidos a domicilio
│   │   └── pago.py              # Control de pagos
│   ├── routes/                  # Blueprints por rol
│   │   ├── auth.py              # Login/logout con búsqueda multi-rol
│   │   ├── mesero.py            # Gestión de pedidos
│   │   ├── cocina.py            # Cola de preparación
│   │   ├── admin.py             # Administración del sistema
│   │   └── cliente.py           # Menú, domicilios e historial
│   ├── services/pedidos.py      # Validación y construcción de pedidos
│   └── templates/               # Vistas HTML (Jinja2 + Bootstrap 5)
│       ├── base.html
│       ├── auth/
│       ├── cliente/
│       ├── mesero/
│       ├── cocina/
│       └── admin/
├── database/
│   ├── schema.sql               # Esquema refactorizado + datos iniciales
│   └── seed_admin.py            # Script para crear usuario administrador
├── .env                         # Variables de entorno (NO subir a git)
├── requirements.txt
└── run.py                       # Punto de entrada
```

## Instalación y ejecución

### 1. Crear entorno virtual
```bash
python -m venv venv
venv\Scripts\activate        # Windows
```

### 2. Instalar dependencias
```bash
pip install -r requirements.txt
```

### 3. Configurar base de datos
Configura las credenciales copiando y editando el archivo de ejemplo:
```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Edita `.env` con tu usuario y contraseña de PostgreSQL. Crea la base de datos e importa el esquema desde PowerShell:
```powershell
createdb -U postgres polirestaurante
psql -U postgres -d polirestaurante -f database/schema.sql
```

El `.env` debe usar `POSTGRES_HOST`, `POSTGRES_PORT` (5432), `POSTGRES_USER`, `POSTGRES_PASSWORD` y `POSTGRES_DB`. También puedes configurar una URL completa, por ejemplo `DATABASE_URL=postgresql://usuario:clave@localhost:5432/polirestaurante`; el driver Psycopg se selecciona automáticamente. Los nombres `MYSQL_*` anteriores ya no se leen. Si el usuario de PostgreSQL no es `postgres`, reemplázalo en los comandos por un rol con permiso para crear la base.

### 4. Crear usuario administrador
```bash
python database/seed_admin.py
```
El script solicita la contraseña sin mostrarla. Si el correo ya existe, actualiza su contraseña.

### 5. Correr la aplicación
Para iniciar desde Windows con un doble clic:
```text
ejecutar-app.bat
```

El archivo crea el entorno virtual si hace falta, instala las dependencias y verifica la conexión a PostgreSQL antes de iniciar.

También puedes iniciar manualmente:
```bash
python run.py
```

Abre `http://127.0.0.1:5009`. El sistema tiene estos roles:

- **Administrador:** configura usuarios, productos y mesas, y consulta indicadores.
- **Mesero:** registra pedidos de salón, para llevar y domicilios; actualiza entregas y pagos.
- **Cocina:** consulta la cola y avanza los estados de preparación.
- **Cliente:** se registra desde la pantalla de login, pide productos disponibles y consulta su historial.

Para demostración local, el administrador inicial es:
- **Email:** admin@polirestaurante.com
- **Password:** admin123

Los pagos se registran en modo manual: el cliente elige un método y queda pendiente hasta que un mesero o administrador confirme el resultado. No hay cobro real por pasarela electrónica.

La aplicación inicia con debug desactivado y escucha solo en `127.0.0.1`. Para habilitar debug durante desarrollo local, establece `FLASK_DEBUG=1`. No uses las credenciales de demostración ni la clave de desarrollo en producción; configura un `SECRET_KEY` aleatorio y un servidor WSGI con HTTPS.

La aplicación ahora utiliza PostgreSQL. El esquema crea tablas y datos de menú de demostración en una base nueva; cambiar el motor no copia registros existentes de MySQL. Si necesitas conservar datos previos, debes exportarlos y migrarlos por separado antes de retirar la base anterior.

Los precios del menú de demostración están en pesos colombianos (COP), sin centavos. Para una base ya creada, ejecuta una sola vez `database/migrations/20261127_precios_cop.sql` en la base de datos configurada; en una base nueva, `database/schema.sql` ya carga esos valores. Los precios son orientativos y puedes editarlos desde la administración.

### Pruebas
Los tests están separados por nivel. `integration` cubre rutas y flujos con Flask y SQLite en memoria; `unit` cubre la configuración aislada; `compatibility` verifica que los modelos compilen para PostgreSQL.

Ejecutar todos los tests:
```bash
python -m unittest discover -s tests
```

Ejecutar una categoría:
```bash
python -m unittest discover -s tests/unit
python -m unittest discover -s tests/integration
python -m unittest discover -s tests/compatibility
```

La suite usa `unittest`; si pytest está instalado, también puede ejecutar todos los archivos con `pytest`.

GitHub Actions ejecuta la suite en cada push y pull request para Python 3.12 y 3.13. Los envíos de login y registro están limitados a 5 por minuto e identificados por IP; las visitas normales a esos formularios no consumen el límite. Para despliegues con varias instancias configura `RATELIMIT_STORAGE_URI` con un almacenamiento compartido (por ejemplo, Redis). En local se usa memoria.

La administración permite editar usuarios y productos. Las cuentas se desactivan en vez de borrarse para conservar la trazabilidad; los productos incluidos en pedidos históricos se ocultan del menú y no se eliminan. La confirmación del pago es manual y su estado actualizado se muestra en el historial y detalle del cliente; no se envían correos ni se procesa un cobro electrónico.

## Documentación Scrum

El backlog del producto, los requisitos funcionales, las historias de usuario, los criterios de aceptación y la planificación por sprints están en [backlog-scrum.md](backlog-scrum.md).

La estimación con Planning Poker, priorización de Wiegers, requisitos no funcionales, diagramas de arquitectura, trade-offs, patrones y ADR están en [documentacion-arquitectura.md](documentacion-arquitectura.md).

El alcance, la estrategia, los criterios, los recursos y los criterios de entrada y salida de las pruebas están documentados en [plan-pruebas.md](plan-pruebas.md).

Los mockups visuales correspondientes al Sprint 1 están en [mockups-sprint-1.html](mockups-sprint-1.html). Ábrelos en el navegador para tomar las capturas que se incluirán en el informe final.

El informe [entrega-sprint-1.md](entrega-sprint-1.md) conserva el alcance histórico del primer sprint. Para la entrega completa, usa este README, el backlog y la documentación de arquitectura enlazada arriba.
