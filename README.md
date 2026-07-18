# Sistema de Gestión de Órdenes de Servicio y Cotizaciones

Esqueleto funcional del sistema descrito en el mega-prompt: reemplaza el
proceso manual en Excel para radicados, cotizaciones, aprobaciones y
Órdenes de Servicio.

## Qué incluye esta entrega

- Proyecto Django con las **12 apps** del diseño: `core`, `usuarios`,
  `proveedores`, `negocios`, `radicados`, `cotizaciones`, `ordenes`,
  `contabilidad`, `adjuntos`, `auditoria`, `dashboard`, `reportes`,
  `configuracion`.
- **Modelos completos** para el flujo núcleo (ver detalle en la
  sección de abajo) y la **regla de negocio central del consecutivo**
  ya implementada y probada en `ordenes/services.py`.
- **Vistas reales del flujo completo** con HTMX + Bootstrap 5,
  reemplazando el uso del admin de Django para operar el día a día:
  - **Contratista**: lista "Mis cotizaciones" (solo ve las suyas, de
    su Proveedor), crear/editar cotización con formset de ítems
    (agregar filas dinámicamente vía HTMX sin recargar la página),
    enviar a Coordinador.
  - **Coordinador**: bandeja de cotizaciones pendientes (filtrada por
    sus zonas asignadas), pantalla de revisión con **Aprobar**
    (genera el consecutivo oficial y la Orden — la zona se deriva
    automáticamente del Negocio, nunca se escoge a mano) o
    **Devolver** (con motivo, sin generar consecutivo).
  - **Jefe**: bandeja de Órdenes pendientes de aprobación definitiva
    (filtrada por zona), **Aprobar** o **Rechazar** con motivo.
  - **Listado general de Órdenes emitidas**, con alcance según el rol
    (Contratista solo ve las suyas; Coordinador/Jefe solo las de sus
    zonas; Administrador ve todas).
  - Login personalizado y redirección automática a la pantalla que
    corresponde a cada rol al iniciar sesión.
  - **PDF institucional de la Orden de Servicio** (ReportLab, Python
    puro — sin dependencias de sistema como Pango/Cairo): logo, QR,
    consecutivo tratado como sello oficial, datos de
    proveedor/negocio/radicado, tabla de ítems, totales (subtotal,
    descuento, IVA, total) y firmas. Se descarga desde el detalle de
    la cotización, la revisión del Jefe y el listado de Órdenes
    emitidas, con el mismo control de permisos por rol/zona que el
    resto de la app (probado con tests: generación de bytes válidos,
    descarga real por HTTP, y que un contratista de otro proveedor no
    pueda acceder al PDF).
- **Proyecto listo para desplegar con Supabase (Postgres) + Render**:
  - `DATABASE_URL` se lee vía `dj-database-url`; si no existe, cae en
    SQLite local automáticamente (no rompe el desarrollo local).
  - WhiteNoise sirve los estáticos comprimidos en producción.
  - `render.yaml` (Blueprint) con las variables de entorno ya
    definidas; solo falta pegar el `DATABASE_URL` de Supabase a mano.
    Se despliega como runtime nativo de Python (`env: python`), sin
    Docker: como el PDF usa ReportLab (Python puro), no hace falta.
    Queda un `Dockerfile` opcional en el repo por si prefieres
    contenedorizar de todas formas.
  - Ver la sección "Desplegar en Supabase + Render" más abajo.
- Identidad visual propia (no Bootstrap por defecto): paleta navy +
  ámbar inspirada en señalética industrial, tipografía IBM Plex
  Sans/Mono, y el consecutivo de cada Orden tratado visualmente como
  un **sello oficial** (monoespaciado, con borde) — el mismo
  tratamiento que debería heredar el PDF institucional más adelante.
- **7 tests automatizados**: 6 unitarios sobre la regla del
  consecutivo (`ordenes/tests.py`) + 1 de integración que simula el
  flujo completo por HTTP real (login → crear cotización → enviar →
  aprobar coordinador → aprobar jefe → aparece en el listado),
  detectando errores de plantillas/urls que los tests unitarios no
  cubren.
- Comando `python manage.py seed_demo` que crea de una vez una zona,
  negocio, proveedor y un usuario de cada rol (contraseña
  `demo1234`) para poder probar el flujo sin cargar nada a mano.
- Modelo base `BaseModel` con **soft delete** y trazabilidad
  (creado_por / creado_en / actualizado_en) para toda la app.
- Todo también sigue registrado en el **admin de Django** por si se
  necesita administración de catálogos (zonas, cuentas contables,
  etc.) que todavía no tiene pantalla propia.

## Qué NO incluye todavía (siguientes iteraciones, por diseño)

- Envío de correos y tareas en segundo plano (Celery + Redis) — las
  dependencias ya están declaradas en `requirements.txt`.
- Dashboard con gráficas y reportes.
- Registro automático en `HistorialEvento` desde cada acción (el
  modelo ya existe; falta conectar los `TODO` marcados en
  `ordenes/services.py`).
- Subida de adjuntos desde la cotización (el modelo `Adjunto`
  genérico ya existe; falta la pantalla).
- Endpoints de Django REST Framework.
- Logo real de la empresa en el PDF (hoy hay un emblema "SGO"
  genérico generado en CSS — reemplázalo en
  `templates/ordenes/pdf_orden.html`, clase `.logo`).
- Almacenamiento persistente de adjuntos: el disco de Render es
  efímero (se borra en cada deploy). Cuando se implemente la subida
  de archivos, conviene usar Supabase Storage o S3 vía
  `django-storages` (ya está en `requirements.txt`).

## Cómo correrlo

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env              # y ajusta los valores

python manage.py migrate
python manage.py seed_demo        # crea datos + usuarios de prueba
python manage.py test             # corre los 7 tests
python manage.py runserver
```

Luego entra a `http://127.0.0.1:8000/` (redirige al login). Usuarios
creados por `seed_demo` (todos con contraseña `demo1234`):

| Usuario             | Rol         | Notas                          |
|----------------------|-------------|---------------------------------|
| `contratista_demo`  | Contratista | Proveedor: Refrigeración XYZ    |
| `coordinador_demo`  | Coordinador | Zona: Eje Cafetero               |
| `jefe_demo`          | Jefe        | Zona: Eje Cafetero               |
| `admin`              | Administrador | Superusuario, acceso a `/admin/` |

## Cómo probar el flujo de punta a punta

1. Entra como `contratista_demo` → **Mis cotizaciones** → **+ Nueva
   cotización** → elige el radicado `MC267587`, agrega un ítem →
   **Guardar como borrador**.
2. Desde el detalle, **Enviar a Coordinador**.
3. Cierra sesión, entra como `coordinador_demo` → aparece en su
   **Bandeja Coordinador** → **Revisar** → asigna cuenta contable y
   centro de costo → **Aprobar y generar Orden**. Verás el
   consecutivo oficial (`C1`, `C2`...) recién generado.
4. Cierra sesión, entra como `jefe_demo` → aparece en su **Bandeja
   Jefe** → **Revisar** → **Aprobar definitivamente**.
5. La orden ya aparece en **Órdenes emitidas** con estado `Aprobada`.

## Desplegar en Supabase + Render

### 1. Base de datos en Supabase

1. Crea un proyecto en [supabase.com](https://supabase.com).
2. Ve a **Project Settings → Database → Connection string → URI** y
   copia el connection string (usa el de conexión **directa**, puerto
   `5432`, para empezar).
3. Reemplaza `[YOUR-PASSWORD]` por la contraseña que definiste al
   crear el proyecto.

### 2. Despliegue en Render

Este repo ya trae `render.yaml`, así que el camino más corto es:

1. Sube el repo a GitHub/GitLab.
2. En Render: **New → Blueprint** → selecciona el repo → Render lee
   `render.yaml` automáticamente y crea el servicio (runtime nativo de
   Python — no hace falta Docker, porque el PDF institucional usa
   ReportLab, que es Python puro).
3. En el dashboard del servicio, ve a **Environment** y pega a mano
   el `DATABASE_URL` de Supabase (por seguridad no viaja en el repo,
   por eso quedó como `sync: false` en `render.yaml`).
4. Deploy. El propio `build.sh` corre `migrate` durante el build, así
   que las tablas quedan creadas automáticamente en Supabase la
   primera vez.
5. Entra a `https://tu-servicio.onrender.com/`, y desde ahí crea tu
   primer superusuario:
   - Opción rápida: usa la consola/Shell de Render (**Shell** en el
     dashboard del servicio) y corre `python manage.py seed_demo` o
     `python manage.py createsuperuser`.

### Notas importantes para producción

- **Adjuntos**: el disco de Render es efímero — cualquier archivo
  subido a `media/` se pierde en el próximo deploy. Mientras no se
  implemente Supabase Storage/S3 (ver roadmap), evita depender de
  adjuntos subidos en producción.
- **Conexiones a Supabase**: el plan free de Render corre una sola
  instancia, así que la conexión directa (puerto `5432`) alcanza
  perfectamente. Si en algún momento escalas a varias instancias/workers,
  cambia a la cadena del **Transaction Pooler** de Supabase (puerto
  `6543`) para no agotar el límite de conexiones concurrentes.
- **DEBUG**: `render.yaml` ya lo deja en `False`. Nunca lo actives en
  producción (expone información sensible en los errores).

## Estructura de carpetas

```
gestion_ordenes/
├── core/            # choices y BaseModel (soft delete, auditoría)
├── usuarios/         # Usuario custom + roles
├── negocios/          # Zona, Negocio, Ciudad, Sistema, Equipo, CuentaContable, CentroCosto
├── proveedores/
├── radicados/         # 1 radicado -> N órdenes
├── cotizaciones/      # Cotizacion + ItemCotizacion
├── ordenes/            # OrdenServicio + ConsecutivoZona + services.py (regla clave)
├── contabilidad/       # stub, próxima iteración
├── adjuntos/            # Adjunto genérico (Cotizacion u OrdenServicio)
├── auditoria/            # HistorialEvento (bitácora inmutable)
├── dashboard/            # stub
├── reportes/              # stub
└── configuracion/          # stub
```

## Roadmap sugerido para las próximas iteraciones

1. Conectar `HistorialEvento` a cada transición de estado.
2. Notificaciones por correo vía Celery.
3. Dashboard con las métricas listadas en el mega-prompt original.
4. Subida de adjuntos desde la cotización (modelo `Adjunto` ya existe).
5. Reemplazar el logo/emblema genérico del PDF por el logo real de la empresa.
