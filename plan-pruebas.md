# Plan de pruebas - PoliRestaurante

## 1. Objetivo y alcance

Este plan define las actividades necesarias para verificar que PoliRestaurante gestiona correctamente usuarios, productos, pedidos, preparación, entregas, domicilios y pagos manuales.

El objetivo es comprobar los requisitos funcionales de mayor riesgo, prevenir regresiones y proporcionar evidencia repetible antes de cada entrega. Las pruebas se orientan a los criterios de aceptación y al comportamiento observable por cada rol.

### Incluido en el alcance

- Inicio y cierre de sesión.
- Registro y autenticación de usuarios por rol.
- Restricción de rutas y operaciones según permisos.
- Registro y disponibilidad de productos.
- Asignación de mesas y liberación posterior.
- Creación de pedidos y cálculo de totales.
- Transiciones de estado de pedido y domicilio.
- Registro manual de pagos.
- Edición y baja lógica de usuarios; edición y eliminación segura de productos.
- Reportes administrativos con filtros por fecha e ingresos de pagos confirmados.
- Confirmación manual de pago visible en el historial y detalle del cliente.
- Limitación de solicitudes de login/registro y cabeceras HTTP de seguridad.
- Paginación de usuarios, productos, pedidos del cliente e informes.
- Direcciones guardadas y historial del cliente.
- Configuración de PostgreSQL y compilación de las restricciones de los modelos.
- Pruebas de datos inválidos, cantidades fuera de rango y productos no disponibles.
- Recuperación ante errores de datos y conexión.

### Fuera del alcance inicial

- Cobro real mediante pasarela electrónica.
- Pruebas de infraestructura con múltiples servidores PostgreSQL.
- Pruebas físicas de entrega o reparto.
- Pruebas de compatibilidad en navegadores no incluidos en la matriz.
- Pruebas de seguridad avanzadas, auditoría externa y pentesting.
- Prueba de cancelaciones o modificaciones de pedidos, mientras no estén implementadas.

## 2. Estrategia y niveles de prueba

| Nivel | Herramienta | Responsable | Alcance principal | Cuándo se ejecuta |
|---|---|---|---|---|
| Unitaria | Python `unittest` | Desarrolladores | Reglas de dominio de pedidos: validación de líneas y cálculo decimal de subtotales; configuración PostgreSQL aislada | En cada cambio de dominio o configuración |
| Integración | Flask test client y SQLite en memoria | Desarrolladores | Rutas, formularios, sesiones, permisos y persistencia de relaciones | En cada pull request |
| Compatibilidad de esquema | SQLAlchemy y dialecto PostgreSQL | Desarrolladores | Compilación de los modelos para verificar restricciones y sintaxis específica del motor | Cuando cambien modelos o restricciones |
| Sistema/E2E | Playwright, pendiente de incorporar | QA | Flujos completos desde la interfaz con los cuatro roles | Antes de cada versión |
| Aceptación UAT | Cliente o dueño del producto | Propietario y usuarios | Criterios HU-01 a HU-14 | Al cierre de cada iteración |
| No funcional | Pruebas de integración y k6/JMeter u OWASP ZAP, pendientes de incorporar | Desarrolladores y especialistas | Cabeceras de seguridad, rate limiting, rendimiento y concurrencia | Antes de producción |

Los tests están organizados en `tests/unit`, `tests/integration` y `tests/compatibility`. La suite actual tiene 8 pruebas unitarias, 19 de integración y 1 de compatibilidad (28 en total). Las pruebas funcionales usan SQLite en memoria y no dependen de servicios externos; la compatibilidad PostgreSQL se comprueba compilando las tablas con el dialecto correspondiente, no conectándose a un servidor PostgreSQL.

## 3. Casos prioritarios

| ID | Requisito relacionado | Caso de prueba | Resultado esperado |
|---|---|---|---|
| PT-01 | RF-01, HU-01 | Iniciar sesión con credenciales válidas e inválidas | Redirección según rol o mensaje de credenciales incorrectas |
| PT-02 | RF-02, RF-24, HU-14 | Acceder a rutas protegidas desde otro rol | El sistema deniega la acción o devuelve 404/403 según la ruta |
| PT-03 | RF-05, RF-06, HU-03 | Crear y desactivar un producto | Se conserva el producto y deja de estar disponible para pedidos |
| PT-04 | RF-09, RF-10, HU-05 | Crear pedido con dos productos y cantidades conocidas | Calcula subtotales y total sin errores de precisión |
| PT-05 | RF-22, HU-14 | Enviar producto agotado, cantidad cero o líneas incompletas | Rechaza el pedido y no crea registros |
| PT-06 | RF-11, RF-16, HU-04, HU-07 | Asociar mesa y entregar el último pedido activo | Mesa pasa a ocupada y luego vuelve a disponible |
| PT-07 | RF-12, RF-13, HU-08, HU-09 | Cambiar pendiente a en preparación y a listo | Solo permite las transiciones válidas |
| PT-08 | RF-18, HU-10 | Registrar domicilio con dirección válida | Crea domicilio asociado al pedido y en estado pendiente |
| PT-09 | RF-19, HU-11 | Registrar pago manual | El pago inicia pendiente y puede cambiar a pagado o rechazado |
| PT-10 | RF-20, HU-12 | Consultar pedido propio y pedido ajeno | Propietario obtiene detalle; otro cliente recibe 404 |
| PT-11 | RF-21, HU-13 | Consultar indicadores como administrador | Se muestran totales, pedidos del día y pedidos activos |
| PT-12 | Configuración PostgreSQL | Construir URL con componentes y contraseña especial | Crea un URI `postgresql+psycopg` válido |
| PT-13 | Configuración PostgreSQL | Proporcionar `DATABASE_URL` MySQL | Se rechaza con un error explícito |
| PT-14 | Seguridad | Enviar formularios protegidos sin CSRF | Respuesta 400 y ausencia de registro |
| PT-15 | Gestión administrativa | Editar datos de un producto y eliminar uno sin pedidos asociados | Se guardan los cambios y el producto sin historial se elimina |
| PT-16 | Gestión administrativa | Eliminar un producto asociado a pedidos | Se conserva el producto histórico y queda fuera del menú |
| PT-17 | Gestión administrativa | Editar y desactivar un usuario | Se actualizan sus datos, se impide el acceso y se conservan sus relaciones |
| PT-18 | Reportes admin | Filtrar pedidos por fechas y consultar ingresos | Se muestran únicamente los pedidos del período e ingresos de pagos confirmados |
| PT-19 | Pago, HU-10 | Confirmar pago como mesero y consultar pedido como cliente | El detalle y el historial identifican el pago confirmado |
| PT-20 | Paginación | Consultar la página siguiente de usuarios/productos/pedidos | Se muestran resultados de la página solicitada y se mantienen los controles |
| PT-21 | Seguridad | Exceder el límite de intentos en login | El endpoint responde HTTP 429 después del umbral |
| PT-22 | Seguridad | Consultar cualquier respuesta HTTP | Incluye `X-Content-Type-Options`, `X-Frame-Options` y `Referrer-Policy` |
| PT-23 | Dominio de pedidos | Validar cantidades duplicadas/fuera de rango y subtotales | Rechaza líneas inválidas y calcula importes con `Decimal` |
| PT-24 | Moneda local | Mostrar precios COP en menú, pedidos y administración; intentar guardar centavos | Usa separadores colombianos, etiqueta COP y rechaza precios con fracciones de peso |

## 4. Entorno y datos de prueba

### Entorno actual

- Sistema operativo: Windows.
- Python: versión usada por el entorno virtual del proyecto.
- Framework: Flask 3.0.3.
- Base funcional de pruebas: SQLite en memoria.
- Base objetivo de operación: PostgreSQL 14 o superior.
- Driver: `psycopg[binary]`.
- Puerto local esperado: `127.0.0.1:5009`.

### Preparación

```powershell
python -m venv venv
.\venv\Scripts\activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests
```

Cada prueba funcional crea sus tablas con `db.create_all()` y elimina los datos al terminar. Los casos usan usuarios, productos y pedidos propios de prueba. No deben conectarse a datos reales ni utilizar información de clientes.

Para pruebas contra PostgreSQL se debe usar una base separada, nunca la base de producción. El entorno se configura mediante `.env`, usando variables `POSTGRES_*` o una `DATABASE_URL` PostgreSQL válida.

### Datos mínimos

- Un usuario administrador.
- Un usuario mesero.
- Un usuario de cocina.
- Dos usuarios cliente.
- Una categoría y al menos tres productos: disponible, no disponible y con precio decimal.
- Una mesa disponible.
- Direcciones propia y ajena para validar acceso.
- Métodos de pago efectivo, tarjeta, transferencia y QR.

## 5. Roles y responsabilidades

| Rol | Responsable |
|---|---|
| Desarrollador backend | Diseña y mantiene pruebas unitarias e integración; corrige fallos detectados |
| Desarrollador frontend | Comprueba formularios, mensajes y navegación por rol |
| Líder de pruebas / QA | Ejecuta pruebas de sistema, define datos E2E y registra evidencia |
| Product Owner o cliente | Aprueba criterios de aceptación y realiza UAT |
| Líder técnico | Revisa cobertura, riesgos y bloqueo del pipeline |
| Equipo Scrum | Actualiza casos afectados en cada iteración |

## 6. Criterios de entrada y salida

### Entrada

- Requisitos o historias modificadas tienen criterios de aceptación claros.
- El código compila y arranca en el entorno local.
- Las variables de entorno de prueba están configuradas.
- Las migraciones o el esquema PostgreSQL están disponibles.
- Las pruebas de datos de prueba no usan información real de clientes.

### Salida

- Todas las pruebas automatizadas programadas para la entrega quedan aprobadas.
- No existen defectos críticos ni altos abiertos.
- Los flujos principales funcionan con los roles administrador, mesero, cocina y cliente.
- Las pruebas de pedido verifican productos disponibles, cantidades, total y permisos.
- La configuración PostgreSQL y el esquema cumplen las restricciones documentadas.
- Cada fallo conocido tiene responsable, severidad y fecha de corrección.
- La evidencia y el informe se guardan junto con la entrega.

### Umbrales propuestos

Mientras no exista una medición formal en el repositorio, se propone que la suite no rebase los siguientes umbrales:

- Cero errores o fallos en la suite actual.
- Cobertura mínima propuesta del 80 % de líneas en las reglas de dominio.
- Cobertura mínima propuesta del 70 % de ramas en funciones de pedido y autenticación.
- Tiempo objetivo de la suite unitaria e integración: menor de 10 minutos.

La cobertura es un indicador de ejecución, no demuestra por sí sola la calidad de las aserciones. Las revisiones deben verificar casos límite y el contenido de las aserciones.

## 7. Cronograma por sprint

| Momento | Actividades |
|---|---|
| Inicio de cada sprint | Revisar historias, asignar casos y actualizar este plan |
| Desarrollo | Crear pruebas junto al código; ejecutar unidad e integración localmente |
| Integración de pull request | Ejecutar la suite completa antes de fusionar |
| Fin del sprint | Ejecutar flujos E2E, UAT y revisar defectos |
| Antes de una versión | Ejecutar pruebas de humo, carga inicial y revisión de seguridad |
| Después de producción | Realizar pruebas de humo y monitorear errores |

El workflow `.github/workflows/tests.yml` ejecuta la suite en cada push y pull request, en Python 3.12 y 3.13. Una falla bloquea el job de pruebas; la protección de la rama debe configurarse en GitHub para exigir dicho job antes de fusionar.

## 8. Riesgos y mitigaciones

| Riesgo | Probabilidad | Impacto | Mitigación |
|---|---:|---:|---|
| PostgreSQL difiere de SQLite en restricciones o tipos | Media | Alto | Mantener pruebas de compilación y ejecutar pruebas de integración en PostgreSQL antes de liberar |
| Datos de prueba dejan registros o afectan casos | Media | Medio | Usar transacciones aisladas y limpiar base antes y después de cada clase |
| Una prueba pasa sin verificar el resultado relevante | Media | Alto | Usar aserciones sobre estado persistido, respuesta y efectos secundarios |
| Las pruebas E2E dependen de selectores frágiles | Media | Medio | Usar atributos accesibles o nombres visibles y mantener pocos casos E2E |
| Ausencia de CI permite integración con pruebas fallidas | Alta | Alto | Crear workflow de GitHub Actions antes de liberar |
| Cambios de estado no están centralizados | Media | Medio | Extraer y probar reglas de transición como unidad |
| Los umbrales de cobertura crean incentivos superficiales | Media | Medio | Revisar casos límite y calidad de aserciones, no solo el porcentaje |

## 9. Métricas e informe

Al final de cada ejecución se registra:

- Número total de pruebas.
- Pruebas aprobadas y fallidas.
- Pruebas omitidas.
- Tiempo total de ejecución.
- Cobertura de líneas y ramas, una vez incorporado `coverage.py`.
- Defectos por módulo y severidad.
- Lista de casos pendientes o bloqueados.
- Versión del código, rama y entorno utilizado.

Comando actual:

```bash
python -m unittest discover -s tests
```

Para ejecutar una categoría, se puede indicar su carpeta, por ejemplo `python -m unittest discover -s tests/unit`. Resultado esperado de una ejecución válida: 28 pruebas aprobadas con la suite actual. Este número debe actualizarse cuando se agreguen o eliminen pruebas.

## 10. Entregables

- `tests/unit/test_database_config.py`: pruebas unitarias de configuración PostgreSQL.
- `tests/integration/test_workflows.py`: pruebas de flujos y permisos.
- `tests/compatibility/test_postgres_schema.py`: prueba de compatibilidad de modelos con el dialecto PostgreSQL.
- `tests/unit/test_order_domain.py`: pruebas unitarias de validaciones y cálculos de pedidos.
- `tests/unit/test_currency_format.py`: pruebas de formato local para COP.
- `.github/workflows/tests.yml`: ejecución de pruebas en integración continua.
- Este plan de pruebas.
- Registro de defectos encontrados y su estado.
- Evidencia de ejecución en consola o CI.
- Informe final con cobertura y resumen de resultados.

## 11. Referencias

- ISO/IEC/IEEE 29119-3: documentación de pruebas de software.
- ISO/IEC 25010: características de calidad del producto.
- ISTQB: terminología y procesos de pruebas.
- Documentación oficial de `unittest`: https://docs.python.org/3/library/unittest.html
- Documentación oficial de Flask testing: https://flask.palletsprojects.com/en/stable/testing/
- `pytest` no es necesario en la implementación actual; la suite existente usa `unittest`.
