@echo off
setlocal
cd /d "%~dp0"

echo ========================================
echo    PoliRestaurante - Iniciar aplicacion
echo ========================================
echo.

if not exist ".env" (
    if exist ".env.example" (
        copy ".env.example" ".env" >nul
        echo Se creo el archivo .env desde .env.example.
        echo Configura las credenciales de PostgreSQL y ejecuta este archivo otra vez.
    ) else (
        echo ERROR: No existe el archivo .env.example.
    )
    pause
    exit /b 1
)

where python >nul 2>nul
if errorlevel 1 (
    where py >nul 2>nul
    if errorlevel 1 (
        echo ERROR: No se encontro Python. Instala Python 3 y agregalo al PATH.
        pause
        exit /b 1
    )
    set "PYTHON_CMD=py -3"
) else (
    set "PYTHON_CMD=python"
)

if not exist "venv\Scripts\python.exe" (
    echo Creando entorno virtual...
    %PYTHON_CMD% -m venv venv
    if errorlevel 1 (
        echo ERROR: No se pudo crear el entorno virtual.
        pause
        exit /b 1
    )
)

echo Instalando o verificando dependencias...
"venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: No se pudieron instalar las dependencias.
    pause
    exit /b 1
)

echo Verificando conexion con PostgreSQL...
"venv\Scripts\python.exe" -c "from app import create_app; from app.extensions import db; from sqlalchemy import text; app=create_app(); ctx=app.app_context(); ctx.push(); db.session.execute(text('SELECT 1 FROM productos LIMIT 1')); print('Conexion y tabla de productos verificadas.')"
if errorlevel 1 (
    echo.
    echo ERROR: No se pudo conectar a PostgreSQL o no se encontro el esquema.
    echo Revisa las variables POSTGRES_* o DATABASE_URL en .env.
    echo Si la base esta vacia, crea polirestaurante e importa database\schema.sql.
    pause
    exit /b 1
)

echo.
echo Abriendo PoliRestaurante en http://127.0.0.1:5009
echo Para detener el servidor, presiona Ctrl+C.
echo.
"venv\Scripts\python.exe" run.py

echo.
echo La aplicacion se cerro.
pause
