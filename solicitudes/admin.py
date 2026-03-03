"""
Panel administrativo Django para gestión de solicitudes académicas.
"""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.html import format_html
from .models import Usuario, TipoSolicitud, EstadoSolicitud, Solicitud, TrazabilidadSolicitud, ProgramaFormacion, FormacionEstudiante


@admin.register(Usuario)
class UsuarioAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'rol', 'documento', 'is_active', 'fecha_creacion')
    list_filter = ('rol', 'is_active', 'is_staff')
    search_fields = ('username', 'email', 'first_name', 'last_name', 'documento')
    ordering = ('-fecha_creacion',)
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Rol y datos adicionales', {'fields': ('rol', 'documento', 'telefono', 'programa_academico')}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('Rol y datos adicionales', {'fields': ('rol', 'documento', 'telefono', 'programa_academico')}),
    )


@admin.register(TipoSolicitud)
class TipoSolicitudAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'nombre', 'activo')
    list_filter = ('activo',)
    search_fields = ('codigo', 'nombre')


@admin.register(EstadoSolicitud)
class EstadoSolicitudAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'nombre', 'orden', 'es_final', 'muestra_color')
    list_editable = ('orden', 'es_final')
    ordering = ('orden',)

    def muestra_color(self, obj):
        return format_html(
            '<span style="background:{}; padding:2px 8px; border-radius:4px; color:white;">{}</span>',
            obj.color, obj.color
        )
    muestra_color.short_description = 'Color'


class TrazabilidadSolicitudInline(admin.TabularInline):
    model = TrazabilidadSolicitud
    extra = 0
    readonly_fields = ('estado_anterior', 'estado_nuevo', 'usuario', 'observacion', 'fecha')
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Solicitud)
class SolicitudAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'titulo_corto', 'tipo', 'solicitante', 'estado', 'fecha_creacion', 'revisado_por')
    list_filter = ('estado', 'tipo', 'fecha_creacion')
    search_fields = ('codigo', 'titulo', 'descripcion', 'solicitante__username')
    readonly_fields = ('codigo', 'fecha_creacion', 'fecha_actualizacion')
    inlines = [TrazabilidadSolicitudInline]
    date_hierarchy = 'fecha_creacion'

    def titulo_corto(self, obj):
        return obj.titulo[:50] + '...' if len(obj.titulo) > 50 else obj.titulo
    titulo_corto.short_description = 'Título'


@admin.register(TrazabilidadSolicitud)
class TrazabilidadSolicitudAdmin(admin.ModelAdmin):
    list_display = ('solicitud', 'estado_anterior', 'estado_nuevo', 'usuario', 'fecha')
    list_filter = ('estado_nuevo', 'fecha')
    search_fields = ('solicitud__codigo', 'observacion')
    readonly_fields = ('solicitud', 'estado_anterior', 'estado_nuevo', 'usuario', 'observacion', 'fecha')


@admin.register(ProgramaFormacion)
class ProgramaFormacionAdmin(admin.ModelAdmin):
    list_display = ('codigo', 'nombre', 'activo')
    list_filter = ('activo',)
    search_fields = ('codigo', 'nombre')


@admin.register(FormacionEstudiante)
class FormacionEstudianteAdmin(admin.ModelAdmin):
    list_display = ('estudiante', 'programa', 'fecha_inicio', 'fecha_fin', 'estado', 'fecha_creacion')
    list_filter = ('estado', 'programa')
    search_fields = ('estudiante__username', 'estudiante__first_name', 'programa__nombre')
    raw_id_fields = ('estudiante',)
    date_hierarchy = 'fecha_creacion'
