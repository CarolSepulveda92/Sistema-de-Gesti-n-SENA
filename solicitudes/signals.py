"""
Señales para registrar trazabilidad al cambiar estado de una solicitud.
"""
from django.db.models.signals import pre_save
from django.dispatch import receiver
from .models import Solicitud, TrazabilidadSolicitud


@receiver(pre_save, sender=Solicitud)
def registrar_cambio_estado(sender, instance, **kwargs):
    if instance.pk:
        try:
            anterior = Solicitud.objects.get(pk=instance.pk)
            if anterior.estado_id != instance.estado_id:
                TrazabilidadSolicitud.objects.create(
                    solicitud=instance,
                    estado_anterior=anterior.estado,
                    estado_nuevo=instance.estado,
                    usuario=instance.revisado_por,
                    observacion=getattr(instance, '_observacion_cambio', '')
                )
        except Solicitud.DoesNotExist:
            pass
