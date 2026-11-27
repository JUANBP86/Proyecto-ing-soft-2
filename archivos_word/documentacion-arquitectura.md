# PoliRestaurante - Estimación y arquitectura

Este documento complementa el backlog de [backlog-scrum.md](backlog-scrum.md) y registra las estimaciones, priorización y decisiones de arquitectura del proyecto. Los valores de calidad y de Wiegers son objetivos iniciales del equipo, no mediciones de un sistema desplegado.

## 3. Estimación con Planning Poker

### Participantes y reglas

- **Mateo Quitian Maldonado**
- **Juan Manuel Bohorquez Perez**
- Se estima esfuerzo relativo en puntos Fibonacci: 1, 2, 3, 5, 8, 13 y 21; no son horas.
- El equipo lee la historia y sus criterios de aceptación, aclara dudas y revela sus votos simultáneamente.
- Ante una diferencia, quienes eligieron los valores extremos explican sus supuestos; se vuelve a votar hasta acordar un valor o registrar la incertidumbre.

### Registro inicial

Las estimaciones consolidadas ya existentes en el backlog se conservan como **base propuesta**. Los archivos disponibles no contienen votos individuales ni actas de una sesión; por eso no se atribuyen votos ni consensos reales a los integrantes. Para completar la ceremonia, el equipo debe registrar las cartas reveladas y confirmar o corregir la estimación propuesta.

| Historia | Base propuesta (pts) | Voto Mateo | Voto Juan | Acuerdo del equipo |
|---|---:|---|---|---|
| HU-01 Iniciar sesión | 3 | Pendiente de sesión | Pendiente de sesión | 3 propuesto |
| HU-02 Administrar usuarios | 5 | Pendiente de sesión | Pendiente de sesión | 5 propuesto |
| HU-03 Gestionar productos | 5 | Pendiente de sesión | Pendiente de sesión | 5 propuesto |
| HU-04 Consultar mesas | 3 | Pendiente de sesión | Pendiente de sesión | 3 propuesto |
| HU-05 Registrar pedido | 8 | Pendiente de sesión | Pendiente de sesión | 8 propuesto |
| HU-06 Consultar pedidos activos | 3 | Pendiente de sesión | Pendiente de sesión | 3 propuesto |
| HU-07 Entregar pedido | 3 | Pendiente de sesión | Pendiente de sesión | 3 propuesto |
| HU-08 Gestionar cola de cocina | 5 | Pendiente de sesión | Pendiente de sesión | 5 propuesto |
| HU-09 Marcar pedido como listo | 3 | Pendiente de sesión | Pendiente de sesión | 3 propuesto |
| HU-10 Registrar domicilio | 8 | Pendiente de sesión | Pendiente de sesión | 8 propuesto |
| HU-11 Registrar pago | 8 | Pendiente de sesión | Pendiente de sesión | 8 propuesto |
| HU-12 Consultar historial del cliente | 5 | Pendiente de sesión | Pendiente de sesión | 5 propuesto |
| HU-13 Consultar indicadores | 3 | Pendiente de sesión | Pendiente de sesión | 3 propuesto |
| HU-14 Validar operaciones | 5 | Pendiente de sesión | Pendiente de sesión | 5 propuesto |

Las estimaciones son relativas al alcance descrito en las historias. HU-05, HU-10 y HU-11 requieren especial discusión por sus validaciones y dependencias; los puntos deben actualizarse si el equipo reduce o amplía ese alcance.

## 4. Priorización del backlog con Wiegers

Se aplica la fórmula presentada en clase:

**Prioridad = (Valor × 0.30 − Costo × 0.20 − Riesgo × 0.25) / Dependencias**

Para hacerla calculable, se usa una escala de **1 a 5** en cada factor: Valor representa beneficio para el negocio; Costo, esfuerzo de implementación; Riesgo, incertidumbre técnica; y Dependencias, prerrequisitos de otras historias (1 = ninguno, 5 = cuatro o más). En Costo, Riesgo y Dependencias, 5 representa mayor esfuerzo, incertidumbre o dependencia; Dependencias nunca es cero. Riesgo se interpreta aquí como riesgo/incertidumbre de implementación y, siguiendo la fórmula de la presentación, penaliza la prioridad. Los puntajes son una valoración inicial del equipo y deben revisarse con el Product Owner. En empates se favorece menor dependencia y luego la historia Must frente a Should.

| Orden | Historia | Valor | Costo | Riesgo | Dependencias | Puntaje Wiegers |
|---:|---|---:|---:|---:|---:|---:|
| 1 | HU-01 Iniciar sesión | 5 | 2 | 4 | 1 | 0.1000 |
| 2 | HU-13 Consultar indicadores | 3 | 2 | 1 | 3 | 0.0833 |
| 3 | HU-03 Gestionar productos | 5 | 3 | 3 | 2 | 0.0750 |
| 4 | HU-09 Marcar pedido como listo | 5 | 2 | 4 | 3 | 0.0333 |
| 5 | HU-04 Consultar mesas | 4 | 2 | 3 | 2 | 0.0250 |
| 6 | HU-06 Consultar pedidos activos | 4 | 2 | 3 | 3 | 0.0167 |
| 7 | HU-08 Gestionar cola de cocina | 5 | 3 | 4 | 2 | -0.0500 |
| 8 | HU-07 Entregar pedido | 4 | 2 | 4 | 4 | -0.0500 |
| 9 | HU-12 Consultar historial del cliente | 3 | 3 | 2 | 4 | -0.0500 |
| 10 | HU-02 Administrar usuarios | 4 | 3 | 3 | 2 | -0.0750 |
| 11 | HU-05 Registrar pedido | 5 | 5 | 5 | 3 | -0.2500 |
| 12 | HU-11 Registrar pago | 4 | 5 | 5 | 4 | -0.2625 |
| 13 | HU-10 Registrar domicilio | 3 | 5 | 4 | 4 | -0.2750 |
| 14 | HU-14 Validar operaciones | 5 | 3 | 5 | 1 | -0.3500 |

El orden numérico no sustituye las dependencias funcionales ni la clasificación Must/Should del backlog: por ejemplo, HU-05 es prerrequisito práctico de varias historias de pedidos, aunque el costo y riesgo reducen su puntuación. Antes de planificar un sprint, el Product Owner debe resolver esos bloqueos y revisar los puntajes con el equipo. La priorización no implica quitar validaciones de seguridad o integridad a una historia de menor puntuación.

## 5. Requisitos no funcionales y atributos de calidad

Los siguientes objetivos cubren todos los atributos externos e internos enumerados en la presentación. Son criterios propuestos para la solución; deben verificarse antes de afirmar que están cumplidos.

### Atributos externos

| Atributo | Requisito / criterio de aceptación | Solución propuesta |
|---|---|---|
| Disponibilidad | Disponibilidad mensual objetivo de 99.5% durante el horario operativo acordado, excluyendo mantenimientos anunciados. | Despliegue en un servidor administrado, supervisión de disponibilidad, reinicio controlado y procedimiento de recuperación. Medir con monitor HTTP. |
| Instalabilidad | Una persona del equipo debe poder instalar la aplicación siguiendo el README en una máquina limpia en 30 minutos, sin editar código ni subir secretos al repositorio. | El esquema `database/schema.sql` y el script `database/seed_admin.py` están disponibles. Falta validar en una instalación limpia que la base se cree sin duplicar datos y que el administrador inicial se configure de forma segura. |
| Integridad | Ningún pedido confirmado debe guardar un total distinto de la suma de sus detalles; pedidos, pagos y mesas deben respetar sus relaciones y estados válidos. | Restricciones de base de datos, validaciones de servidor y transacciones atómicas; pruebas de totales, claves foráneas y transiciones. |
| Interoperabilidad | La aplicación debe comunicarse con PostgreSQL 14+ mediante el driver configurado y servir páginas por HTTP(S) estándar en los navegadores objetivo del curso. | SQLAlchemy y Psycopg 3 detrás de la configuración de Flask; limitar dependencias de navegador a HTML, CSS y JavaScript estándar. |
| Performance | Con 20 usuarios concurrentes y datos de prueba representativos, el percentil 95 de las páginas principales debe ser menor a 2 segundos, excluyendo latencia de red externa. | Medir con prueba de carga; optimizar consultas e índices antes de agregar caché; paginar listados si su volumen lo requiere. |
| Confiabilidad | En una operación fallida, el pedido debe quedar completo o no persistir; una falla no debe dejar mesas ocupadas por pedidos que no fueron creados. | Agrupar inserciones y actualización de mesa en una transacción SQLAlchemy; rollback y registro de errores. |
| Robustez | Entradas inválidas o estados no permitidos deben producir un mensaje controlado, sin error 500 ni modificación parcial. | Validar tipo, cantidades, IDs, disponibilidad, pertenencia y transición en el servidor; manejar errores de formulario y probar casos límite. |
| Safety (seguridad física) | El sistema no controla equipos físicos ni es un sistema de seguridad vital; no debe presentar el estado de una orden como una garantía de inocuidad alimentaria. | Mantener el sistema como apoyo administrativo, mostrar estados de pedido y no automatizar equipos; los procedimientos de manipulación de alimentos siguen siendo responsabilidad del restaurante. |
| Seguridad | Solo usuarios autenticados y autorizados pueden ejecutar acciones de su rol; las contraseñas no se almacenan en texto plano y no se exponen secretos en producción. | Flask-Login, controles de rol en servidor, hashes de Werkzeug, protección CSRF en formularios POST, secreto desde variable de entorno, HTTPS en producción y `debug=False`. |
| Usabilidad | Un usuario de cada rol debe completar sus tareas principales sin ayuda, y los errores de formulario deben identificar el campo y la acción correctiva. | Formularios consistentes, etiquetas y mensajes claros, navegación por rol, diseño adaptable y pruebas de aceptación con mesero, cocina y administrador. |

### Atributos internos

| Atributo | Requisito / criterio de aceptación | Solución propuesta |
|---|---|---|
| Eficiencia | Las consultas de cola y listados deben evitar consultas repetidas por cada elemento; los tiempos se verifican con datos de prueba representativos. | Usar relaciones SQLAlchemy de forma consciente, medir consultas lentas y crear índices sobre estados, fechas y claves de relación cuando el perfil lo justifique. |
| Modificabilidad | Un cambio en una regla de transición de pedido no debe requerir replicar esa regla en varias rutas. | Mantener blueprints por rol y trasladar reglas del dominio a métodos/servicios reutilizables; agregar pruebas de regresión. |
| Portabilidad | La misma versión debe iniciar en Windows y Linux con una versión de Python y PostgreSQL compatibles, sin cambios de código. | Evitar rutas dependientes del sistema operativo, leer configuración del entorno y documentar versiones y comandos de instalación. |
| Reusabilidad | La autenticación, cálculo de totales y validaciones compartidas deben poder invocarse desde los flujos que las necesiten sin duplicar implementación. | Reutilizar modelos, extensiones y lógica de dominio; evitar copiar validaciones entre blueprints. |
| Escalabilidad | La arquitectura debe admitir el crecimiento inicial de hasta 100 usuarios concurrentes y 100,000 pedidos históricos sin rediseño funcional, aceptando que se requiera ampliar recursos y optimizar consultas. | Mantener el monolito modular y la base de datos separada; usar paginación, índices, seguimiento de métricas y pruebas de carga antes de escalar verticalmente. |
| Verificabilidad | Cada flujo crítico (login/roles, pedido, transición de cocina, entrega y cálculo) debe tener pruebas repetibles; las reglas de dominio deben poder probarse sin navegador. | Incorporar pruebas unitarias de dominio y pruebas de integración con base de datos de prueba; registrar comandos de ejecución y criterios de aceptación. |

**Brechas de seguridad antes de producción:** `config.py` incluye un secreto de respaldo y el README publica credenciales de demostración. Deben reemplazarse por valores gestionados fuera del repositorio. La aplicación requiere HTTPS y configuración segura de cookies en el servidor de producción.

## 6. Diagrama de componentes

El diagrama refleja la aplicación existente: fábrica Flask, blueprints, plantillas Jinja, modelos SQLAlchemy y PostgreSQL. No se representa una capa de servicios separada que todavía no existe.

```mermaid
flowchart LR
    Browser[ navegador web ]
    subgraph FlaskApp[Aplicación Flask PoliRestaurante]
        Factory[Fábrica de aplicación]
        Auth[Blueprint de autenticación]
        Mesero[Blueprint de mesero]
        Cocina[Blueprint de cocina]
        Admin[Blueprint de administración]
        Templates[Plantillas Jinja y Bootstrap]
        Login[Flask-Login]
        Models[Modelos de dominio SQLAlchemy]
        ORM[Flask-SQLAlchemy]
        Config[Configuración desde entorno]
        Factory --> Auth
        Factory --> Mesero
        Factory --> Cocina
        Factory --> Admin
        Factory --> Login
        Auth --> Login
        Auth --> Models
        Mesero --> Models
        Cocina --> Models
        Admin --> Models
        Auth --> Templates
        Mesero --> Templates
        Cocina --> Templates
        Admin --> Templates
        Models --> ORM
        Config --> Factory
    end
    DB[(PostgreSQL 14+)]
    Browser -->|HTTP/HTTPS| Auth
    Browser -->|HTTP/HTTPS| Mesero
    Browser -->|HTTP/HTTPS| Cocina
    Browser -->|HTTP/HTTPS| Admin
    ORM -->|Psycopg 3| DB
```

## 7. Diagrama de despliegue

El repositorio ejecuta `run.py` con el servidor de desarrollo Flask en `127.0.0.1:5009`, con debug desactivado por defecto. No configura proxy ni servidor WSGI de producción. El siguiente diagrama es la **topología objetivo para producción**, no una infraestructura ya desplegada.

```mermaid
flowchart LR
    User[Usuario]
    Browser[Navegador]
    subgraph Host[Servidor de aplicación - Linux]
        Proxy[Proxy inverso TLS<br/>Nginx]
        WSGI[Servidor WSGI<br/>Gunicorn]
        App[Aplicación Flask<br/>PoliRestaurante]
        Proxy -->|HTTP interno| WSGI
        WSGI --> App
    end
    subgraph DataHost[Servidor de datos privado]
        PostgreSQL[(PostgreSQL 14+)]
        Backup[Copias de seguridad cifradas]
        PostgreSQL --> Backup
    end
    User --> Browser
    Browser -->|HTTPS| Proxy
    App -->|Conexión privada<br/>Psycopg/SQLAlchemy| PostgreSQL
```

La configuración de producción debe mantener PostgreSQL fuera del acceso público, gestionar los secretos en el entorno del servidor, desactivar el modo debug, habilitar TLS, limitar el acceso administrativo y probar restauraciones de copias de seguridad.

## 8. Diagramas de secuencia

### Inicio de sesión

```mermaid
sequenceDiagram
    actor U as Usuario
    participant B as Navegador
    participant R as auth.py
    participant L as Flask-Login
    participant M as Modelos de usuario
    participant DB as PostgreSQL
    U->>B: Ingresa correo y contraseña
    B->>R: POST /login
    R->>M: Buscar cuenta activa por correo
    M->>DB: Consultar Administrador, Mesero, Cocina y Cliente
    DB-->>M: Usuario o ausencia
    M-->>R: Usuario encontrado
    R->>M: Verificar hash de contraseña
    alt Credenciales inválidas
        R-->>B: Mostrar error y mantener login
    else Credenciales válidas
        R->>L: login_user(usuario)
        L-->>R: Sesión iniciada
        R-->>B: Redirigir a /dashboard
        B->>R: GET /dashboard
        R-->>B: Redirigir según rol disponible
    end
```

> La ruta `/dashboard` redirige explícitamente a los paneles de mesero, cocina o administrador. Aunque se consulta el modelo Cliente al autenticar, el código actual no tiene una ruta de panel para ese rol.

### Creación de pedido

```mermaid
sequenceDiagram
    actor Me as Mesero
    participant B as Navegador
    participant R as mesero.py
    participant ORM as SQLAlchemy
    participant DB as PostgreSQL
    Me->>B: Abre nuevo pedido
    B->>R: GET /mesero/nuevo-pedido
    R->>ORM: Consultar mesas, categorías y productos disponibles
    ORM->>DB: SELECT
    DB-->>R: Datos para el formulario
    R-->>B: Formulario
    Me->>B: Envía tipo, productos, cantidades y mesa opcional
    B->>R: POST /mesero/nuevo-pedido
    alt Sin productos
        R-->>B: Mostrar validación y conservar formulario
    else Pedido con productos
        R->>ORM: Crear Pedido y detalles; calcular total
        opt Pedido de salón con mesa
            R->>ORM: Asociar PedidoMesa y ocupar mesa
        end
        R->>DB: Persistir cambios
        DB-->>R: Confirmación
        R-->>B: Redirigir a /mesero/
    end
```

### Avance del pedido en cocina

```mermaid
sequenceDiagram
    actor Co as Cocina
    participant B as Navegador
    participant R as cocina.py
    participant ORM as SQLAlchemy
    participant DB as PostgreSQL
    Co->>B: Abre cola de cocina
    B->>R: GET /cocina/
    R->>ORM: Consultar pendientes y en preparación, por antigüedad
    ORM->>DB: SELECT pedidos ORDER BY created_at
    DB-->>B: Cola de pedidos
    Co->>B: Cambia estado del pedido
    B->>R: POST /cocina/pedido/{id}/estado
    R->>R: Validar transición permitida
    alt Transición válida
        R->>DB: Actualizar estado y confirmar
        DB-->>R: Confirmación
        R-->>B: Mensaje de éxito
    else Transición inválida
        R-->>B: Mensaje de error sin cambiar estado
    end
```

### Entrega del pedido

```mermaid
sequenceDiagram
    actor Me as Mesero
    participant B as Navegador
    participant R as mesero.py
    participant ORM as SQLAlchemy
    participant DB as PostgreSQL
    Me->>B: Solicita entregar pedido
    B->>R: POST /mesero/pedido/{id}/entregar
    R->>ORM: Consultar pedido
    alt Pedido listo
        R->>ORM: Marcar entregado y comprobar pedidos activos por mesa
        ORM->>DB: Guardar pedido y liberar mesas sin otros pedidos activos
        DB-->>R: Confirmación
        R-->>B: Mensaje de éxito
    else Pedido no listo
        R-->>B: Informar que no puede entregarse aún
    end
```

Los diagramas describen el flujo previsto a partir del código. La consistencia ante errores de base de datos debe reforzarse con transacciones y validaciones, tal como se plantea en los RNF.

## 9. Trade-offs

| Decisión o preferencia | Requisito que se favorece | Requisito que se sacrifica / costo aceptado |
|---|---|---|
| Mantener un monolito Flask modular en vez de microservicios | Instalabilidad, modificabilidad del equipo pequeño y entrega rápida | Escalabilidad independiente y despliegue independiente por módulo; se acepta escalar inicialmente la aplicación como una unidad. |
| Renderizar páginas con Jinja y Bootstrap en vez de una SPA | Simplicidad, portabilidad y menor costo de desarrollo | Interactividad avanzada y desacoplamiento frontend/backend; se acepta navegación tradicional y menor riqueza de interfaz. |
| Usar PostgreSQL relacional con transacciones | Integridad y confiabilidad de pedidos, pagos y mesas | Escalado horizontal y tolerancia a fallos avanzados; se acepta una base central que requiere respaldo y capacidad planificada. |
| Validar cada acción en el servidor y usar autenticación por sesión | Seguridad e integridad | Menos pasos y más comodidad; la sesión y los controles de rol agregan configuración y fricción de inicio de sesión. |
| Posponer caché y procesamiento asíncrono hasta medir | Modificabilidad, verificabilidad y rapidez de implementación | Menor rendimiento bajo picos de carga; se acepta optimizar al alcanzar el umbral de performance acordado. |
| Mantener formularios HTML y controles accesibles antes que animaciones | Usabilidad, portabilidad e instalabilidad | Apariencia e interacciones más sofisticadas; se acepta una interfaz funcional antes que altamente personalizada. |

Las preferencias de calidad favorecen **integridad, seguridad y mantenibilidad** por encima de escalabilidad masiva y efectos visuales, dado el tamaño del equipo y el alcance académico. Si cambian el volumen de usuarios o el contexto operativo, se deben revisar estas decisiones.

## 10. Patrones de diseño por integrante

Los patrones son distintos entre los dos integrantes y no corresponden a MVC, DAO ni Manager.

### Mateo Quitian Maldonado — Strategy para métodos de pago

- **Problema:** cada método de pago (efectivo, tarjeta, transferencia o QR) puede necesitar validaciones y confirmaciones diferentes. Condicionales por método concentrados en las rutas dificultarían agregar opciones.
- **Aplicación:** crear una interfaz `PaymentStrategy` con operaciones de validación y procesamiento; implementar estrategias concretas para cada método y seleccionar la estrategia a partir del método solicitado. Un servicio de pagos registra el resultado en el modelo existente `Pago`.
- **Ubicación propuesta:** `app/services/pagos/` (estrategias y servicio), integrado con `app/models/pago.py` y una futura ruta de pagos.
- **Límite:** no almacenar datos sensibles de tarjeta; una integración real con pasarela requiere definir proveedor y manejo de credenciales. El flujo actual registra el método y deja el pago pendiente para confirmación manual; la pasarela electrónica queda fuera del alcance.
- **Trade-off:** facilita extender y probar métodos, a costa de más clases; se justifica cuando se implemente el flujo de pagos.

### Juan Manuel Bohorquez Perez — State para el ciclo de vida del pedido

- **Problema:** las transiciones (`pendiente` → `en_preparacion` → `listo` → `entregado`) están comprobadas en distintas rutas; duplicarlas puede permitir saltos o estados inconsistentes.
- **Aplicación:** encapsular las transiciones y acciones permitidas en estados de pedido (`Pendiente`, `EnPreparacion`, `Listo`, `Entregado`, `Cancelado`) y exponer una operación de transición en el dominio `Pedido`. Las rutas de cocina y mesero solicitan la transición; el estado actual decide si se acepta y se persiste.
- **Ubicación propuesta:** `app/domain/pedidos/estados.py`, usado por `app/models/pedido.py`, `app/routes/cocina.py` y `app/routes/mesero.py`.
- **Trade-off:** centraliza reglas y facilita pruebas, a costa de más estructura que un mapa de transiciones; conviene aplicarlo cuando se amplíen estados, cancelaciones y pagos.

## 11. Decisiones de arquitectura (ADR)

Los registros siguen los campos de la presentación: contexto, decisión, justificación, consecuencias, riesgos y alternativas.

### ADR-001: Aplicación monolítica modular

- **Estado:** Aceptado.
- **Contexto:** PoliRestaurante es desarrollado por dos integrantes y cubre flujos relacionados de administración, mesero y cocina. No hay necesidad demostrada de despliegues independientes.
- **Decisión:** Mantener una única aplicación Flask organizada en blueprints por rol y modelos de dominio compartidos.
- **Justificación:** Reduce el esfuerzo de operación y permite compartir la transacción de pedido y mesa. La estructura existente en `app/routes/` y `app/models/` ya sigue esta dirección.
- **Consecuencias positivas:** instalación y despliegue simples; menor latencia entre módulos; pruebas de integración directas.
- **Consecuencias negativas:** los módulos escalan y se despliegan juntos; hay que mantener límites claros para que el monolito no se acople excesivamente.
- **Riesgos:** crecimiento de rutas con lógica de negocio repetida; mitigar con reglas de dominio reutilizables y pruebas.
- **Alternativas consideradas:** microservicios (complejidad desproporcionada para dos integrantes y el alcance actual); funciones serverless (no necesarias para el flujo síncrono y con dependencia de proveedor).

### ADR-002: Renderizado del lado del servidor

- **Estado:** Aceptado.
- **Contexto:** La interfaz actual usa plantillas Jinja y Bootstrap; el sistema consiste principalmente en formularios y paneles internos.
- **Decisión:** Mantener renderizado del lado del servidor y no introducir una SPA separada por ahora.
- **Justificación:** Reutiliza el stack existente, disminuye componentes que deben instalarse y simplifica autenticación basada en sesión.
- **Consecuencias positivas:** menor complejidad de despliegue, interfaz funcional sin un pipeline frontend independiente.
- **Consecuencias negativas:** navegación tradicional y menos flexibilidad para interacciones ricas; backend y vistas comparten ciclo de despliegue.
- **Riesgos:** formularios deberán incorporar protección CSRF y validaciones consistentes antes de una exposición pública.
- **Alternativas consideradas:** SPA con API REST (más complejidad y duplicación de contratos para el equipo actual).

### ADR-003: PostgreSQL relacional mediante SQLAlchemy

- **Estado:** Aceptado.
- **Contexto:** Pedidos, productos, detalles, mesas y pagos tienen relaciones y requieren consistencia transaccional. Se selecciona PostgreSQL 14+, SQLAlchemy y Psycopg 3.
- **Decisión:** Usar PostgreSQL como persistencia y SQLAlchemy como ORM.
- **Justificación:** Las relaciones y transacciones favorecen la integridad del dominio; se conserva SQLAlchemy y se cambia el motor/driver sin alterar las reglas de negocio.
- **Consecuencias positivas:** claves foráneas, consultas relacionales y transacciones para operaciones del restaurante.
- **Consecuencias negativas:** dependencia operacional de un servidor PostgreSQL y necesidad de gestionar respaldos, migraciones y credenciales. El esquema debe crearse en la base PostgreSQL; los datos que estuvieran en MySQL no se copian automáticamente.
- **Riesgos:** falta de disponibilidad de la base interrumpe los flujos; mitigar con respaldos comprobados, monitoreo y restauración documentada.
- **Alternativas consideradas:** MySQL (no seleccionado para estandarizar la entrega en PostgreSQL); SQLite (simple para pruebas, pero no elegido para operación compartida); NoSQL (no aporta ventaja clara para las relaciones y restricciones actuales).

### ADR-004: Sesiones de usuario con Flask-Login

- **Estado:** Aceptado.
- **Contexto:** La aplicación web usa formularios HTML y los usuarios operan por navegador según su rol.
- **Decisión:** Mantener Flask-Login y sesiones firmadas mediante cookies para autenticar usuarios, con autorización verificada en cada ruta protegida.
- **Justificación:** Se integra con Flask y con la arquitectura de renderizado actual sin agregar un proveedor de identidad externo.
- **Consecuencias positivas:** integración directa con los blueprints y carga del usuario autenticado; contraseñas verificadas mediante hashes.
- **Consecuencias negativas:** requiere proteger la clave de sesión, configurar cookies seguras y evitar falsificación de solicitudes.
- **Riesgos:** el valor de respaldo de `SECRET_KEY` no es adecuado para producción; configurar un secreto fuerte por entorno, HTTPS, cookies seguras y mantener `debug=False` antes del despliegue.
- **Alternativas consideradas:** OAuth2/JWT (útiles para clientes API o federación, pero agregan complejidad no requerida por la aplicación web actual).

### ADR-005: Registro manual de pagos

- **Estado:** Aceptado.
- **Contexto:** El backlog exige guardar método, monto y estado, pero no define una pasarela, cuentas de comercio ni credenciales para cobros electrónicos.
- **Decisión:** El cliente selecciona efectivo, tarjeta, transferencia o QR; la aplicación registra el pago como pendiente. Un mesero o administrador confirma manualmente el resultado como pagado o rechazado, usando el total calculado por el servidor.
- **Justificación:** Permite completar y demostrar el flujo sin simular una autorización bancaria ni almacenar datos de tarjeta.
- **Consecuencias positivas:** no requiere integrar ni administrar credenciales de un proveedor externo; historial del método y del estado queda persistido.
- **Consecuencias negativas:** el estado `pagado` es una confirmación operativa del restaurante, no una confirmación electrónica de fondos.
- **Riesgos:** errores de conciliación o confirmaciones manuales incorrectas; se limita el cambio de estado a los roles de mesero y administrador y se guarda el método y monto del pedido.
- **Alternativas consideradas:** integrar una pasarela real (se pospone hasta que el restaurante seleccione proveedor y defina credenciales, ambiente y reglas de conciliación).
