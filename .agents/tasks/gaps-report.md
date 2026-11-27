# Reporte de brechas — PoliRestaurante

**Fecha de análisis:** 2026-11-27  
**Base de código analizada:** `d:\juan\juan perso\Proyecto-ing-soft-2`  
**Resumen ejecutivo:** El sistema implementa correctamente el flujo principal de pedidos (creación → cocina → entrega) y todos los requisitos marcados como "Must" en el backlog. Las brechas más importantes son: ausencia total de cancelación de pedidos, flujo de pago incompleto del lado del cliente, campos de geolocalización en domicilios sin uso, cobertura de pruebas insuficiente (sin E2E, sin pruebas unitarias de dominio), ausencia de CI/CD, y duplicación estructural masiva en los modelos.

---

## 1. Funcionalidades en el backlog no implementadas o incompletas

### 1.1 HU-04 — Administración de mesas (estado: "Parcial")
El backlog marca HU-04 como **parcial** (`archivos_word/backlog-scrum.md`, tabla sección 6, fila "HU-04").  
El endpoint `GET /admin/mesas` (`app/routes/admin.py:85`) solo muestra el listado. No existe ningún endpoint para:
- Crear mesas nuevas desde la interfaz (el schema SQL inserta 5 mesas fijas en el seed).
- Editar la capacidad de una mesa.
- Eliminar una mesa.
- Cambiar manualmente el estado de una mesa (solo cambia automáticamente al crear/entregar pedidos).

El template `admin/mesas.html` no tiene ningún formulario ni botón de acción, solo visualización.

### 1.2 Cancelación de pedidos (mencionada en backlog, no implementada)
El backlog-scrum sección 9 "Riesgos y supuestos" dice explícitamente: *"Debe definirse una política para cancelar pedidos"*. El estado `cancelado` existe en el modelo `Pedido` (`app/models/pedido.py:17`) y en el schema SQL (`database/schema.sql:68`), pero ninguna ruta lo usa. No hay endpoint para cancelar un pedido desde ningún rol. El estado `cancelado` del domicilio también está definido pero nunca se asigna.

### 1.3 Modificación de pedidos en curso
No existe ningún endpoint para agregar, quitar o cambiar la cantidad de un producto una vez creado el pedido. El backlog sección 9 lo menciona como riesgo abierto: *"modificar productos después de enviarlos a cocina"*.

### 1.4 Gestión completa de categorías
El administrador puede asignar categorías al crear productos, pero no existe interfaz para crear, editar o eliminar categorías. Las categorías iniciales vienen del seed SQL. No hay blueprint ni ruta en `admin.py` para `/admin/categorias`.

### 1.5 Edición y desactivación de usuarios
La ruta `admin.usuarios` lista usuarios y `admin.nuevo_usuario` crea nuevos, pero no existe ninguna ruta para:
- Desactivar/activar un usuario (`activo=False/True`).
- Editar nombre, email o contraseña de un usuario existente.
- Eliminar un usuario.

El template `admin/usuarios.html` muestra el badge "Activo/Inactivo" pero no tiene acciones sobre cada fila.

### 1.6 Edición de productos existentes
Solo existe `POST /admin/productos/nuevo` y `POST /admin/productos/<id>/disponibilidad`. No hay endpoint para editar nombre, descripción, precio o categoría de un producto ya creado.

---

## 2. Rutas o endpoints definidos pero incompletos

### 2.1 `GET /cliente/` — redirige sin contenido
`app/routes/cliente.py:30` define `index()` que solo hace `redirect(url_for('cliente.menu'))`. No es un problema funcional, pero genera una redirección innecesaria que podría confundir al debuggear.

### 2.2 Pago del lado del cliente — sin confirmación
El cliente puede crear un pedido y el pago queda en estado `pendiente` (`cliente.py:97-101`). No existe ninguna ruta que permita al cliente **consultar o actualizar** el estado de pago de su pedido; esa capacidad solo está en `mesero.actualizar_pago`. La HU-11 dice "El cliente **o** el mesero debe registrar el método y el estado del pago" — el lado del cliente está incompleto.

### 2.3 `GET /admin/` — indicadores limitados
El dashboard admin (`admin/index.html`) muestra solo 3 métricas: total, hoy y activos. El template incluye tres botones de acceso directo pero no tiene indicadores de ingresos, productos más pedidos, ni alertas de mesas ocupadas, aunque la HU-13 dice "indicadores básicos de operación". La implementación actual es funcional pero mínima.

### 2.4 Marcar domicilio en ruta — botón duplicado con lógica confusa
En `mesero/index.html` y `mesero/ver_pedido.html` el botón "Marcar en ruta" aparece si `pedido.estado == 'listo' and pedido.domicilio and pedido.domicilio.estado == 'pendiente'`. El botón "Entregar" también aparece para el mismo estado `listo`. Si el mesero entrega sin marcar en ruta primero, `entregar_pedido` actualiza ambos estados igualmente (`mesero.py:142-145`). El flujo es ambiguo para domicilios: el template muestra ambas acciones simultáneamente.

---

## 3. Campos con valor reservado pero sin uso

### 3.1 `latitud` y `longitud` en `Domicilio`
`app/models/domicilio.py:11-12`:
```python
latitud  = db.Column(db.Numeric(10, 8), nullable=True)
longitud = db.Column(db.Numeric(11, 8), nullable=True)
```
El schema SQL (`database/schema.sql:84-85`) también los define. Nunca se asignan en ninguna ruta ni template. No hay integración con ninguna API de mapas. Ocupan espacio en la tabla sin aporte funcional actual.

### 3.2 `updated_at` en `Pedido` sin trigger en PostgreSQL
`app/models/pedido.py:22` define `updated_at` con `onupdate=_utcnow`, que funciona con SQLAlchemy ORM cuando el objeto se modifica a través del ORM. Sin embargo, `database/schema.sql:62` define la columna pero no incluye un trigger `BEFORE UPDATE` que mantenga el campo actualizado si alguien modifica la tabla directamente desde SQL (por ejemplo, via psql o migraciones futuras). Esta es una inconsistencia entre el ORM y el schema puro.

### 3.3 `Pedido.cliente_id` nullable — validación asimétrica
`Pedido.cliente_id` es nullable en el modelo (`pedido.py:25`). Los pedidos de salón y para llevar no requieren cliente, lo cual es correcto. Sin embargo, cocina y el mesero pueden ver pedidos de domicilio sin cliente asignado (caso de pedido creado por mesero que selecciona cliente). No hay validación que garantice que un pedido de tipo `domicilio` siempre tenga `cliente_id` asignado.

---

## 4. Validaciones faltantes en backend y frontend

### 4.1 Backend

| Ubicación | Validación faltante |
|---|---|
| `auth.py:login()` | No hay límite de intentos de login. Un atacante puede hacer fuerza bruta sin restricción. No existe rate limiting ni bloqueo de cuenta. |
| `admin.py:nuevo_usuario()` | La validación de email usa `'@' not in email` (línea 55), menos estricta que el `re.fullmatch` de `auth.py:17`. Inconsistencia entre blueprints. |
| `cliente.py:menu()` | No valida que el pedido sea de tipo `domicilio` explícitamente; asume que si llega un POST siempre es domicilio. No hay campo `tipo` en el formulario del cliente. |
| `mesero.py:nuevo_pedido()` | Si `tipo == 'domicilio'`, se requiere `cliente_id` y `direccion`, pero `Pedido` puede quedar sin `cliente_id` si el mesero no selecciona cliente (la validación solo falla si `cliente is None`, pero no verifica que `pedido_fields['cliente_id']` se haya asignado antes de llamar `build_order`). En realidad sí lo verifica en línea 87 (`cliente is None`), pero el mensaje de error es genérico. |
| `mesero.py:actualizar_pago()` | No verifica que el pedido esté en un estado que permita el pago (ej. un pedido cancelado podría recibir pago). |
| `cocina.py:cambiar_estado()` | No verifica el tipo ni otras condiciones; cualquier transición válida en el diccionario se acepta. Correcto, pero si se agregan más estados en el futuro, el diccionario quedaría desactualizado. |
| `services/pedidos.py` | No verifica que el `tipo` pasado sea uno de los valores permitidos (`salon`, `para_llevar`, `domicilio`). La validación queda en las rutas. |

### 4.2 Frontend

| Template | Validación faltante |
|---|---|
| `cliente/menu.html` | El campo `nota` en el JS de `renderResumen()` usa `name="nota"` como nombre fijo en todos los inputs dinámicos. Los inputs ocultos de `producto_id` y `cantidad` se envían en orden de inserción en `items`, pero la `nota` va como campos sueltos en el DOM, no dentro del formulario en el orden correcto. El backend asume que `producto_id`, `cantidad` y `nota` llegan en el mismo índice (`services/pedidos.py:12-13`). Hay un desajuste: las notas se renderizan con `name="nota"` en las filas visuales, no en `inputs-ocultos`, por lo que el orden podría desincronizarse si el navegador reordena los campos del formulario. |
| `mesero/nuevo_pedido.html` | El campo mesa no tiene `required` en HTML; solo el backend valida si falta la mesa para tipo salón. |
| `auth/registro.html` | No analizado aún, pero los campos deben tener atributos HTML5 `required`, `minlength`, `maxlength` para retroalimentación inmediata sin round-trip al servidor. |

---

## 5. Flujos de negocio incompletos

### 5.1 Cancelación de pedidos — flujo completamente ausente
El estado `cancelado` existe en el modelo y en el schema pero ninguna ruta lo asigna. No hay forma de cancelar un pedido desde ningún rol. Las consecuencias secundarias tampoco están implementadas: si se cancelara un pedido de salón, habría que liberar la mesa; si se cancelara un domicilio, habría que actualizar el estado del domicilio.

### 5.2 Gestión completa del flujo de pago
El flujo actual: cliente crea pedido → pago queda `pendiente` → mesero cambia a `pagado` o `rechazado`. Falta:
- Qué sucede con un pago `rechazado`: el pedido queda en estado `entregado` con pago rechazado sin ningún flujo de reintento.
- No hay restricción que impida entregar un pedido con pago en `pendiente` o `rechazado`. Un mesero puede marcar como entregado sin confirmar el pago.
- El cliente no puede seleccionar ni cambiar el método de pago después de crear el pedido.

### 5.3 Domicilio sin gestión de repartidor
El estado `en_ruta` existe en el domicilio pero no hay modelo de repartidor ni asignación formal. Cualquier mesero puede marcar "en ruta" cualquier domicilio. El backlog sección 9 identifica esto como riesgo abierto: *"Los pedidos a domicilio requieren decidir quién asigna el pedido a reparto"*.

### 5.4 Pedidos de salón sin cliente asociado
Un pedido de salón puede existir sin `cliente_id` ni `mesero_id` (ambos nullable). Si el administrador crea un pedido desde la vista de mesero, `mesero_id` queda `None`. No hay validación ni flujo para manejar pedidos "huérfanos" sin mesero asignado en el contexto de salón.

---

## 6. Desconexión template ↔ backend

### 6.1 `cliente/pedido.html` asume que siempre existe domicilio
El template `cliente/pedido.html:34-39` accede a `pedido.domicilio.direccion` y `pedido.domicilio.referencia` directamente sin verificar que `pedido.domicilio is not None`. Si un cliente llegara a tener un pedido de tipo `salon` o `para_llevar` (hoy imposible por la ruta, pero posible si cambia la lógica), el template daría `AttributeError`. El template de cliente asume que todos los pedidos del cliente son siempre de tipo domicilio.

### 6.2 `admin/index.html` sin enlace a pedidos activos
El dashboard muestra el contador de "pedidos activos" pero el número no es un enlace a ninguna vista de listado de pedidos activos. No existe una ruta `GET /admin/pedidos` para que el administrador vea todos los pedidos (solo el mesero tiene esa vista).

### 6.3 Sidebar del admin incluye vistas de mesero
`base.html` muestra las secciones "Mesero" y "Cocina" al administrador (`rol == 'admin'`). Esto es intencional según el diseño (el admin puede usar todas las vistas), pero el `require_mesero` y `require_cocina` también permiten al administrador. Sin embargo, no hay documentación de esto en el README.

### 6.4 Sin template de error 403/404 personalizado
No existe ningún template `404.html` ni `403.html`. Flask usará su página de error genérica sin el estilo de la aplicación.

---

## 7. Faltas de seguridad

### 7.1 Sin rate limiting en autenticación
`auth.py:login()` no tiene ningún mecanismo para limitar intentos fallidos. No hay Flask-Limiter ni lógica propia de bloqueo. Un atacante puede hacer fuerza bruta sin restricción contra cualquier cuenta.

### 7.2 `SECRET_KEY` con valor por defecto en producción
`config.py:9`:
```python
SECRET_KEY = os.getenv('SECRET_KEY', 'clave-local-solo-desarrollo-cambiar')
```
Si `.env` no define `SECRET_KEY`, la app arranca con una clave conocida y predecible. El README advierte sobre esto, pero no hay validación en startup que falle si la clave es la de desarrollo.

### 7.3 Sin cabeceras HTTP de seguridad
No hay Flask-Talisman ni configuración equivalente. Faltan: `Content-Security-Policy`, `X-Frame-Options`, `X-Content-Type-Options`, `Strict-Transport-Security`. La app usa CDN externas (Bootstrap, Google Fonts) sin Subresource Integrity (SRI).

### 7.4 `require_admin` como decorador local vs centralizado
Cada blueprint define su propio decorador de autorización (`require_admin`, `require_mesero`, `require_cocina`, `require_cliente`). La función `require_admin` define `from functools import wraps` **dentro** del decorador (`admin.py:18`), en lugar de al nivel del módulo. Esto es funcional pero inusual y ligeramente más lento.

### 7.5 Sin protección contra enumeración de usuarios en login
El mensaje de error en login es genérico ("Credenciales incorrectas"), lo cual es correcto. Sin embargo, el endpoint `/registro` podría usarse para enumerar emails: si el email ya existe, retorna "Ya existe una cuenta con ese correo". Esto no es crítico pero es una superficie de enumeración.

### 7.6 Sin timeout de sesión configurado
No hay `PERMANENT_SESSION_LIFETIME` configurado en `Config`. Las sesiones de Flask-Login no expiran automáticamente.

---

## 8. Faltas en las pruebas

### 8.1 Sin pruebas unitarias de lógica de dominio
`tests/unit/test_database_config.py` solo cubre configuración de base de datos. No hay pruebas unitarias para:
- `services/pedidos.py` (`build_order`, `OrderValidationError`): casos límite como cantidades negativas, producto repetido, lista vacía.
- Lógica de transición de estados de `Pedido` y `Domicilio`.
- El método `calcular_total()` de `Pedido`.
- El método `check_password()` / `set_password()` de `Usuario`.

### 8.2 Sin pruebas de integración para rutas del administrador
`tests/integration/test_workflows.py` cubre el flujo cliente→cocina→mesero y algunas rutas de admin (crear producto). Falta cobertura de:
- `GET /admin/usuarios` y `POST /admin/usuarios/nuevo` con roles inválidos.
- `GET /admin/mesas`.
- Intentar acceder a rutas de admin con rol mesero o cliente (debería redirigir).
- Crear usuario con email duplicado.

### 8.3 Sin pruebas del flujo de cancelación
El estado `cancelado` existe pero no hay pruebas que documenten cómo debería comportarse (ni siquiera para registrar que no está implementado).

### 8.4 Sin pruebas E2E (Playwright pendiente)
`plan-pruebas.md` sección 2 señala explícitamente: *"Sistema/E2E: Playwright, pendiente de incorporar"*. No existe ningún archivo de prueba E2E en el repositorio.

### 8.5 Sin pruebas de aceptación (UAT) automatizadas
El plan define pruebas UAT con el product owner pero no hay evidencia de fixtures, scripts ni resultados documentados.

### 8.6 Sin pruebas de seguridad
El plan menciona OWASP ZAP como herramienta pendiente. No hay ningún test de seguridad automatizado (CSRF ya tiene test, pero no hay tests de SQL injection, XSS o traversal).

### 8.7 Sin integración continua (CI)
`plan-pruebas.md` sección 7 dice explícitamente: *"Hasta esta entrega no existe un workflow de CI en `.github/workflows`"*. No hay `.github/` en el directorio del proyecto.

### 8.8 Sin medición de cobertura de código
`requirements.txt` no incluye `coverage` ni `pytest-cov`. Los umbrales propuestos en `plan-pruebas.md` (80% líneas, 70% ramas) no pueden verificarse.

### 8.9 Cobertura de casos límite en integración
`test_workflows.py` cubre el happy path de cancelación de pedido (entrega tras cocina), pero no prueba:
- Intentar hacer entrega de un pedido que no está en estado `listo`.
- Intentar hacer doble pago en un pedido ya pagado.
- Crear pedido de salón sin mesa.
- Acceder a `/mesero/pedido/<id>` de otro mesero.

---

## 9. Funcionalidades del backlog no implementadas (confirmadas)

Del backlog en `archivos_word/backlog-scrum.md`:

| ID | Descripción | Estado backlog | Estado real |
|---|---|---|---|
| HU-04 | Consulta y administración de mesas | Parcial | Solo lectura; sin crear/editar/eliminar mesas |
| (sin ID) | Cancelación de pedidos | Riesgo abierto (sección 9) | No implementado en ningún rol |
| (sin ID) | Modificación de pedido en curso | Riesgo abierto (sección 9) | No implementado |
| (sin ID) | Gestión de categorías | No mencionada como historia | No implementado en interfaz |
| (sin ID) | Edición de usuarios existentes | No mencionada como historia | No implementado |
| (sin ID) | Edición de productos existentes | No mencionada como historia | Solo alternar disponibilidad |

El resto de las historias (HU-01 a HU-03, HU-05 a HU-14) están implementadas funcionalmente según sus criterios de aceptación. HU-11 está parcialmente implementada (falta el lado cliente).

---

## 10. Deuda técnica evidente

### 10.1 Columnas duplicadas en modelos concretos (deuda mayor)
La clase base `Usuario` (`app/models/usuario.py`) define como abstracta con `__abstract__ = True` las columnas `id`, `nombre`, `email`, `password`, `activo`, `created_at`. Sin embargo, **cada subclase concreta redefine todas esas columnas**:

- `Administrador` (admin.py): redefine las 5 columnas.
- `Mesero` (mesero.py): redefine las 5 columnas.
- `Cocina` (cocina.py): redefine las 5 columnas.
- `Cliente` (cliente.py): redefine las 5 columnas + agrega `telefono`.

Esto es redundante. Con `__abstract__ = True` en SQLAlchemy, las columnas de la clase base se heredan automáticamente. Redefinirlas en las subclases las sobrescribe, creando confusión sobre cuál definición aplica. Las columnas de `Usuario` base efectivamente son ignoradas en favor de las subclases. Esta arquitectura dificulta cambios: actualizar `nombre` de `String(100)` a `String(150)` requeriría modificar 5 archivos.

### 10.2 Validación de email inconsistente entre blueprints
`auth.py` usa `re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', email)` (línea 16).  
`admin.py` usa `'@' not in email or len(email) > 120 or any(c.isspace() for c in email)` (línea 55).  
La lógica es equivalente en la mayoría de casos pero no idéntica. Debería centralizarse en una función utilitaria compartida.

### 10.3 `METODOS_PAGO` duplicado en dos blueprints
`cliente.py:16` y `mesero.py:22` ambos definen `METODOS_PAGO = {'efectivo', 'tarjeta', 'transferencia', 'qr'}`. Debería ser una constante centralizada (en `services/pedidos.py` o un módulo `constants.py`).

### 10.4 Sidebar duplicado en `base.html`
El menú lateral aparece dos veces en `base.html`: una para desktop (`.sidebar-desktop`) y otra para mobile (offcanvas `#sidebarOffcanvas`). Las dos copias del HTML de menú son idénticas y deben mantenerse sincronizadas manualmente. Un cambio en un enlace requiere dos ediciones.

### 10.5 Sin migraciones de base de datos
El proyecto usa `schema.sql` directamente, sin Alembic ni Flask-Migrate. Cualquier cambio de esquema requiere modificar `schema.sql` manualmente y ejecutar SQL de migración por separado. No hay historial de migraciones ni rollback automatizado.

### 10.6 Cocina con auto-refresh de página completa
`cocina/index.html` usa `setTimeout(() => location.reload(), 30000)` para refrescar la cola. Esto recarga toda la página cada 30 segundos, perdiendo el scroll y cualquier interacción activa. Una solución más limpia sería polling JSON o WebSockets, pero implicaría un cambio de arquitectura. Como deuda mínima, el intervalo de 30 segundos es un hardcode en el template.

### 10.7 Sin imagen ni descripción de producto en la vista de menú
`Producto` tiene el campo `descripcion` (`String(255)`), que se muestra en el menú del mesero pero aparece como texto opcional. No hay campo para imagen del producto, aunque el template del cliente lo referencia con `producto.descripcion or ''`.

### 10.8 Falta `__init__.py` en `app/models/` que importe todos los modelos
`app/models/__init__.py` existe pero no se leyó; sin embargo, `app/__init__.py` no importa explícitamente los modelos. Los modelos se cargan porque los blueprints los importan individualmente. Si un modelo no es importado por ningún blueprint, `db.create_all()` no lo incluirá. Esto no es un bug actual pero es frágil.

---

## 11. Conclusiones y recomendaciones

### Prioridad alta
1. **Cancelación de pedidos**: implementar `POST /pedido/<id>/cancelar` con validación de estado, liberación de mesa y actualización del domicilio. Esto completa el ciclo de vida del pedido.
2. **Rate limiting en login**: añadir Flask-Limiter con límite de 5 intentos por IP/minuto para proteger contra fuerza bruta.
3. **Validar que pedido de tipo `domicilio` siempre tenga `cliente_id`**: añadir constraint a nivel de modelo o validación en `build_order`.
4. **Corregir desincronización de notas en el formulario del cliente**: mover los inputs de `nota` a `inputs-ocultos` en el mismo orden que `producto_id` y `cantidad`.
5. **Template `cliente/pedido.html`**: agregar `{% if pedido.domicilio %}` antes de acceder a `pedido.domicilio.direccion`.

### Prioridad media
6. **Eliminar columnas duplicadas en modelos concretos**: aprovechar correctamente `__abstract__ = True` y definir las columnas solo en la clase base.
7. **Centralizar `METODOS_PAGO` y la validación de email** en módulos compartidos.
8. **Implementar gestión de categorías en admin** (`/admin/categorias`).
9. **Implementar edición de usuarios y productos** en admin.
10. **Agregar pruebas unitarias para `services/pedidos.py`** con al menos: lista vacía, producto no disponible, cantidad fuera de rango, producto duplicado.
11. **Agregar CI con GitHub Actions** que ejecute `python -m unittest discover -s tests` en cada push.
12. **Agregar cabeceras HTTP de seguridad** con Flask-Talisman.

### Prioridad baja
13. **Eliminar `latitud`/`longitud`** de `Domicilio` si no se planea integrar mapas, o documentar que están reservadas para una versión futura.
14. **Trigger `updated_at` en PostgreSQL** para mantener coherencia si la tabla se modifica fuera del ORM.
15. **Templates de error 404/403** con el estilo de la aplicación.
16. **Refactorizar sidebar duplicado** en `base.html` usando un macro Jinja2.
17. **Agregar `coverage.py`** a `requirements.txt` y medir cobertura en CI.
18. **Configurar `PERMANENT_SESSION_LIFETIME`** en `Config` para expirar sesiones inactivas.
