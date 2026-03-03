from .models import Notificacion

def notificaciones(request):
    if request.user.is_authenticated and request.user.es_estudiante:
        no_leidas = Notificacion.objects.filter(
            usuario=request.user,
            leida=False
        )
        return {
            'notificaciones_no_leidas': no_leidas,
            'total_no_leidas': no_leidas.count(),
        }
    return {}