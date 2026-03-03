# Sistema de Gestión de Solicitudes Académicas — SENA

Aplicación web con **arquitectura MVC** (Django MVT) que implementa un sistema de gestión de solicitudes académicas con autenticación por roles, base de datos relacional, CRUD completo, trazabilidad de cambios de estado, gestión de programas de formación, notificaciones y generación de certificados en PDF.

---

## Características

- **Autenticación por roles**: Estudiante, Administrativo, Coordinador, Administrador
- **Base de datos relacional**: SQLite por defecto (configurable a PostgreSQL/MySQL)
- **CRUD completo** de solicitudes (crear, listar, ver, editar, eliminar)
- **Trazabilidad**: registro de cada cambio de estado (quién, cuándo, estado anterior/nuevo, observación)
- **Panel administrativo** Django: gestión de usuarios, tipos y estados de solicitud, solicitudes y trazabilidad
- **Módulo de reportes**: filtros por fecha, tipo y estado; exportación a **PDF** y **Excel**
- **Programas de formación**: el administrador crea y publica programas; el estudiante se postula
- **Gestión de postulaciones**: el administrador acepta o rechaza postulaciones desde un modal
- **Notificaciones**: notificación interna (campanita) y correo electrónico automático al cambiar estado
- **Certificado de estudio**: generado en PDF automáticamente cuando el estudiante es aceptado

---

## Requisitos

- Python 3.10+
- pip

---

## Instalación

1. Clonar el repositorio y entrar en la carpeta:

```bash
git clone https://github.com/USUARIO/REPOSITORIO.git
cd REPOSITORIO
```

2. Crear y activar un entorno virtual:

```bash
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac/Linux
```

3. Instalar dependencias:

```bash
pip install -r requirements.txt
```

4. Aplicar migraciones y cargar datos iniciales:

```bash
python manage.py migrate
python manage.py cargar_datos_iniciales
```

5. Crear un usuario administrador:

```bash
python manage.py createsuperuser
```

6. Ejecutar el servidor:

```bash
python manage.py runserver
```

7. Abrir en el navegador:

- **Aplicación**: http://127.0.0.1:8000/
- **Panel admin**: http://127.0.0.1:8000/admin/

---

## Roles y permisos

| Rol | Crear solicitud | Ver todas | Cambiar estado | Reportes | Programas | Admin |
|-----|-----------------|-----------|----------------|----------|-----------|-------|
| Estudiante | ✅ | ❌ | ❌ | ❌ | Ver y postularse | ❌ |
| Administrativo | ❌ | ✅ | ✅ | ✅ | Crear y gestionar | ❌ |
| Coordinador | ❌ | ✅ | ✅ | ✅ | ❌ | ❌ |
| Administrador | ❌ | ✅ | ✅ | ✅ | Crear y gestionar | ✅ |

---

## Flujo del Usuario

### Estudiante
1. Inicia sesión
2. Crea solicitudes académicas desde el dashboard
3. Navega a **Programas de Formación** y se postula a uno disponible
4. Espera la decisión del administrador
5. Recibe notificación interna (campanita) y correo electrónico con el resultado
6. Si fue aceptado → aparece el botón **Descargar certificado** en PDF

### Administrador / Administrativo
1. Inicia sesión
2. Revisa solicitudes y cambia su estado con observaciones
3. Crea programas de formación desde **Gestión Programas → Crear programa**
4. En **Listar programas** ve todos los programas con conteo de postulados pendientes
5. Hace clic en el ícono de personas para ver los inscritos de un programa
6. Cambia el estado de cada postulación desde el modal (Aceptado, No apto, Cancelado, Desertó, Terminado)
7. El estudiante es notificado automáticamente por dos canales

---

## Estructura del Proyecto

```
SENA/
├── config/                        # Configuración del proyecto
│   ├── settings.py
│   └── urls.py
├── solicitudes/                   # App principal
│   ├── models.py                  # Usuario, Solicitud, Programa, Notificacion...
│   ├── views.py                   # Vistas y lógica de negocio por rol
│   ├── forms.py                   # Formularios CRUD y filtros
│   ├── urls.py                    # Rutas de la aplicación
│   ├── admin.py                   # Panel administrativo
│   ├── signals.py                 # Trazabilidad automática
│   ├── context_processors.py      # Notificaciones en navbar
│   └── templates/
│       ├── solicitudes/           # Templates de solicitudes y base
│       └── programas/             # Templates de programas de formación
├── static/
│   └── css/style.css
├── manage.py
└── requirements.txt
```

---

## Modelos principales

| Modelo | Descripción |
|--------|-------------|
| `Usuario` | Extiende AbstractUser con campo `rol` |
| `Solicitud` | Solicitud académica con trazabilidad |
| `TrazabilidadSolicitud` | Registro de cada cambio de estado |
| `TipoSolicitud` | Tipos: Homologación, Reintegro, etc. |
| `EstadoSolicitud` | Estados del flujo de la solicitud |
| `ProgramaFormacion` | Programas publicados por el administrador |
| `FormacionEstudiante` | Postulación del estudiante a un programa |
| `Notificacion` | Notificaciones internas por usuario |

---

## Reportes del aplicativo

Disponible para usuarios con permiso de revisión:

- Filtrar por rango de fechas, tipo y estado
- Ver resultados en pantalla (hasta 100 registros)
- Exportar a **PDF** (ReportLab) o **Excel** (openpyxl)

---

## 📧 Configuración de Email

Para desarrollo, los correos se imprimen en la consola:

```python
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
DEFAULT_FROM_EMAIL = 'sena@sistema.com'
```

Para producción, cambiar a SMTP de Gmail con contraseña de aplicación.

---

## Datos iniciales

El comando `cargar_datos_iniciales` crea:

- **Estados**: Recibida, En revisión, Aprobada, Rechazada, Cancelada
- **Tipos de solicitud**: Homologación, Reintegro, Transferencia, Otro

Para asignar roles a usuarios existentes use el **Panel admin**.

---

## Tecnologías

| Tecnología | Uso |
|------------|-----|
| Django 4.2 | Framework principal |
| Python 3.12 | Lenguaje de programación |
| SQLite | Base de datos |
| Bootstrap 5.3 | Diseño y estilos |
| Bootstrap Icons | Iconografía |
| ReportLab 4.4 | Generación de PDFs |
| openpyxl | Exportación a Excel |
| Django send_mail | Envío de correos |

---

## Licencia

Proyecto de uso académico / SENA.
