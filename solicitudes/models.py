"""
Modelos para el sistema de gestión de solicitudes académicas.
Base de datos relacional con usuarios por roles, solicitudes y trazabilidad.
"""
from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.utils import timezone
from django.conf import settings



class Rol(models.TextChoices):
    ESTUDIANTE = 'EST', 'Estudiante'
    ADMINISTRATIVO = 'ADM', 'Administrativo'
    COORDINADOR = 'COO', 'Coordinador'
    ADMINISTRADOR = 'ADMIN', 'Administrador'


class UsuarioManager(BaseUserManager):
    def create_user(self, username, email=None, password=None, **extra_fields):
        if not username:
            raise ValueError('El usuario debe tener username.')
        email = self.normalize_email(email) if email else ''
        user = self.model(username=username, email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('rol', Rol.ADMINISTRADOR)
        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser debe tener is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser debe tener is_superuser=True.')
        return self.create_user(username, email, password, **extra_fields)


class Usuario(AbstractUser):
    """Usuario del sistema con rol (Estudiante, Administrativo, Coordinador, Administrador)."""
    rol = models.CharField(
        max_length=10,
        choices=Rol.choices,
        default=Rol.ESTUDIANTE
    )
    documento = models.CharField(max_length=20, blank=True)
    telefono = models.CharField(max_length=20, blank=True)
    programa_academico = models.CharField(max_length=200, blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    objects = UsuarioManager()

    class Meta:
        verbose_name = 'Usuario'
        verbose_name_plural = 'Usuarios'
        ordering = ['-fecha_creacion']

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_rol_display()})"

    @property
    def es_estudiante(self):
        return self.rol == Rol.ESTUDIANTE

    @property
    def es_administrativo(self):
        return self.rol == Rol.ADMINISTRATIVO

    @property
    def es_coordinador(self):
        return self.rol == Rol.COORDINADOR

    @property
    def es_administrador(self):
        return self.rol == Rol.ADMINISTRADOR

    def puede_crear_solicitud(self):
        return self.es_estudiante

    def puede_revisar_solicitudes(self):
        return self.rol in (Rol.ADMINISTRATIVO, Rol.COORDINADOR, Rol.ADMINISTRADOR)

    def puede_cambiar_estado(self):
        return self.rol in (Rol.ADMINISTRATIVO, Rol.COORDINADOR, Rol.ADMINISTRADOR)

    def puede_ver_todas_solicitudes(self):
        return self.rol in (Rol.COORDINADOR, Rol.ADMINISTRADOR)


class TipoSolicitud(models.Model):
    """Tipos de solicitud académica (homologación, reintegro, etc.)."""
    codigo = models.CharField(max_length=20, unique=True)
    # codigo = models.CharField(max_length=20, blank=True)
    nombre = models.CharField(max_length=200)
    descripcion = models.TextField(blank=True)
    activo = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'Tipo de solicitud'
        verbose_name_plural = 'Tipos de solicitud'

    def __str__(self):
        return self.nombre


class EstadoSolicitud(models.Model):
    """Estados del flujo de la solicitud (Recibida, En revisión, Aprobada, Rechazada, etc.)."""
    codigo = models.CharField(max_length=20, unique=True)
    # codigo = models.CharField(max_length=20, blank=True)
    nombre = models.CharField(max_length=100)
    descripcion = models.TextField(blank=True)
    orden = models.PositiveIntegerField(default=0)
    es_final = models.BooleanField(default=False)
    color = models.CharField(max_length=7, default='#6c757d')

    class Meta:
        verbose_name = 'Estado de solicitud'
        verbose_name_plural = 'Estados de solicitud'
        ordering = ['orden']

    def __str__(self):
        return self.nombre


class Solicitud(models.Model):
    """Solicitud académica con trazabilidad de estados."""
    # codigo = models.CharField(max_length=30, unique=True, editable=False)
    codigo = models.CharField(max_length=30, unique=True, blank=True)
    tipo = models.ForeignKey(TipoSolicitud, on_delete=models.PROTECT, related_name='solicitudes')
    solicitante = models.ForeignKey(
        Usuario,
        on_delete=models.PROTECT,
        related_name='solicitudes_realizadas'
    )
    estado = models.ForeignKey(
        EstadoSolicitud,
        on_delete=models.PROTECT,
        related_name='solicitudes'
    )
    titulo = models.CharField(max_length=300)
    descripcion = models.TextField()
    observaciones_internas = models.TextField(blank=True)
    archivo_adjunto = models.FileField(upload_to='solicitudes/%Y/%m/', blank=True, null=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    revisado_por = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='solicitudes_revisadas'
    )
    fecha_revision = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = 'Solicitud'
        verbose_name_plural = 'Solicitudes'
        ordering = ['-fecha_creacion']
        permissions = [
            ('revisar_solicitud', 'Puede revisar y cambiar estado de solicitudes'),
            ('ver_todas_solicitudes', 'Puede ver todas las solicitudes'),
        ]

    def __str__(self):
        return f"{self.codigo} - {self.titulo[:50]}"

    # def save(self, *args, **kwargs):
    #     if not self.codigo:
    #         from django.utils import timezone
    #         prefijo = self.tipo.codigo[:3].upper() if self.tipo_id else 'SOL'
    #         self.codigo = f"{prefijo}-{timezone.now().strftime('%Y%m%d')}-{Solicitud.objects.count() + 1:04d}"
    #     super().save(*args, **kwargs)

    def save(self, *args, **kwargs):
        is_new = self.pk is None
        super().save(*args, **kwargs)

        if is_new and not self.codigo:
            prefijo = "SOL"
            fecha = timezone.now().strftime('%Y%m%d')
            self.codigo = f"{prefijo}-{fecha}-{self.pk:04d}"
            super().save(update_fields=['codigo'])

    def es_editable(self):
        return self.estado in ["BORRADOR", "DEVUELTA"]




class TrazabilidadSolicitud(models.Model):
    """Registro de cada cambio de estado para trazabilidad."""
    solicitud = models.ForeignKey(
        Solicitud,
        on_delete=models.CASCADE,
        related_name='trazabilidad'
    )
    estado_anterior = models.ForeignKey(
        EstadoSolicitud,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='trazabilidad_desde'
    )
    estado_nuevo = models.ForeignKey(
        EstadoSolicitud,
        on_delete=models.PROTECT,
        related_name='trazabilidad_hacia'
    )
    usuario = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        related_name='acciones_trazabilidad'
    )
    observacion = models.TextField(blank=True)
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Trazabilidad de solicitud'
        verbose_name_plural = 'Trazabilidad de solicitudes'
        ordering = ['-fecha']

    def __str__(self):
        return f"{self.solicitud.codigo}: {self.estado_anterior} -> {self.estado_nuevo}"

class EstadoFormacion(models.TextChoices):
    POSTULADA = 'POST', 'Postulada'
    CURSANDO  = 'CUR',  'Cursando'
    TERMINADA = 'TER',  'Terminada'
    CANCELADA = 'CAN',  'Cancelada'
    DESERTO   = 'DES',  'Desertó'
    NO_APTO   = 'NAP',  'No apto'

class EstadoPrograma(models.TextChoices):
    ABIERTO = 'AB', 'Abierto'
    CERRADO = 'CE', 'Cerrado'
    POSPUESTO = 'PO', 'Pospuesto'
    FINALIZADO = 'FI', 'Finalizado'

class ProgramaFormacion(models.Model):
    """Programa de formación (curso / formación académica)."""
    codigo = models.CharField(max_length=30, unique=True, blank=True)
    nombre = models.CharField(max_length=300)
    numero_ficha = models.CharField(max_length=50, blank=True, verbose_name='Número de ficha')
    fecha_inscripciones = models.DateField(null=True, blank=True, verbose_name='Fecha de inscripciones')
    fecha_inicio = models.DateField(null=True, blank=True, verbose_name='Fecha de inicio del programa')
    fecha_fin = models.DateField(null=True, blank=True, verbose_name='Fecha fin del programa')
    duracion = models.CharField(max_length=100, blank=True, verbose_name='Duración del programa')
    profesor_encargado = models.CharField(max_length=200, blank=True)
    cupos_disponibles = models.PositiveIntegerField(default=0, verbose_name='Cupos disponibles')
    titulo_obtener = models.CharField(max_length=300, blank=True, verbose_name='Nombre del título a obtener al culminar')
    descripcion = models.TextField(blank=True)
    activo = models.BooleanField(default=True)
    estado_programa = models.CharField(
        max_length=5,
        choices=EstadoPrograma.choices,
        default=EstadoPrograma.ABIERTO,
        verbose_name='Estado del programa'
    )
    class Meta:
        verbose_name = 'Programa de formación'
        verbose_name_plural = 'Programas de formación'
        ordering = ['-fecha_inicio', 'nombre']

    def __str__(self):
        return self.nombre

class FormacionEstudiante(models.Model):
    """Inscripción del estudiante en un programa: fechas y estado."""
    estudiante = models.ForeignKey(
        Usuario,
        on_delete=models.CASCADE,
        related_name='formaciones_academicas'
    )
    programa = models.ForeignKey(
        ProgramaFormacion,
        on_delete=models.PROTECT,
        related_name='inscripciones'
    )
    fecha_inicio = models.DateField(null=True, blank=True)
    fecha_fin = models.DateField(null=True, blank=True)
    estado = models.CharField(
        max_length=10,
        choices=EstadoFormacion.choices,
        default=EstadoFormacion.POSTULADA
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Formación del estudiante'
        verbose_name_plural = 'Formaciones de estudiantes'
        ordering = ['-fecha_creacion']
        unique_together = [['estudiante', 'programa']]

    def __str__(self):
        return f"{self.estudiante} - {self.programa.nombre} ({self.get_estado_display()})"

class Notificacion(models.Model):
    usuario = models.ForeignKey(
        Usuario,
        on_delete=models.CASCADE,
        related_name='notificaciones'
    )
    titulo = models.CharField(max_length=200)
    mensaje = models.TextField()
    leida = models.BooleanField(default=False)
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-fecha']
        verbose_name = 'Notificación'
        verbose_name_plural = 'Notificaciones'

    def __str__(self):
        return f"{self.usuario.username} — {self.titulo}"

