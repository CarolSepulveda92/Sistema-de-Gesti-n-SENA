"""
Comando para cargar datos iniciales: estados y tipos de solicitud.
Uso: python manage.py cargar_datos_iniciales
"""
from django.core.management.base import BaseCommand
from solicitudes.models import EstadoSolicitud, TipoSolicitud


class Command(BaseCommand):
    help = 'Carga estados y tipos de solicitud iniciales'

    def handle(self, *args, **options):
        estados = [
            {'codigo': 'RECIBIDA', 'nombre': 'Recibida', 'orden': 10, 'es_final': False, 'color': '#0d6efd'},
            {'codigo': 'REVISION', 'nombre': 'En revisión', 'orden': 20, 'es_final': False, 'color': '#fd7e14'},
            {'codigo': 'APROBADA', 'nombre': 'Aprobada', 'orden': 30, 'es_final': True, 'color': '#198754'},
            {'codigo': 'RECHAZADA', 'nombre': 'Rechazada', 'orden': 40, 'es_final': True, 'color': '#dc3545'},
            {'codigo': 'CANCELADA', 'nombre': 'Cancelada', 'orden': 50, 'es_final': True, 'color': '#6c757d'},
        ]
        for e in estados:
            obj, created = EstadoSolicitud.objects.update_or_create(
                codigo=e['codigo'],
                defaults={k: v for k, v in e.items() if k != 'codigo'}
            )
            self.stdout.write(self.style.SUCCESS(f"Estado: {obj.nombre} ({'creado' if created else 'actualizado'})"))

        tipos = [
            {'codigo': 'HOMOL', 'nombre': 'Homologación', 'descripcion': 'Solicitud de homologación de asignaturas.'},
            {'codigo': 'REINT', 'nombre': 'Reintegro', 'descripcion': 'Solicitud de reintegro al programa.'},
            {'codigo': 'TRANS', 'nombre': 'Transferencia', 'descripcion': 'Solicitud de transferencia de programa o sede.'},
            {'codigo': 'OTRO', 'nombre': 'Otro', 'descripcion': 'Otras solicitudes académicas.'},
        ]
        for t in tipos:
            obj, created = TipoSolicitud.objects.update_or_create(
                codigo=t['codigo'],
                defaults={'nombre': t['nombre'], 'descripcion': t['descripcion'], 'activo': True}
            )
            self.stdout.write(self.style.SUCCESS(f"Tipo: {obj.nombre} ({'creado' if created else 'actualizado'})"))
        self.stdout.write(self.style.SUCCESS('Datos iniciales cargados correctamente.'))
