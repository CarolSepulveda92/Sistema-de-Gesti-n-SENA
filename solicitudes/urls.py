"""
URLs de la aplicación solicitudes.
"""
from django.urls import path
from . import views

app_name = 'solicitudes'

urlpatterns = [
    path('', views.home, name='home'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('solicitudes/', views.SolicitudListView.as_view(), name='list'),
    path('solicitudes/nueva/', views.SolicitudCreateView.as_view(), name='create'),
    path('solicitudes/<int:pk>/', views.SolicitudDetailView.as_view(), name='detail'),
    path('solicitudes/<int:pk>/editar/', views.SolicitudUpdateView.as_view(), name='update'),
    path('solicitudes/<int:pk>/eliminar/', views.SolicitudDeleteView.as_view(), name='delete'),
    path('solicitudes/<int:pk>/cambio-estado/', views.SolicitudCambioEstadoView.as_view(), name='cambio_estado'),
    path('reportes/', views.reportes, name='reportes'),
    path('formacion-academica/', views.FormacionAcademicaListView.as_view(), name='formacion_academica'),
    path('programas/', views.programas_disponibles, name='programas_disponibles'),
    path('programas/crear/', views.crear_programa, name='crear_programa'),
    path('programas/inscribirse/<int:programa_id>/', views.inscribirse_programa, name='inscribirse_programa'),
    path('gestion/programas/', views.lista_programas_admin, name='lista_programas_admin'),
    path('gestion/programas/<int:programa_id>/inscritos/', views.ver_inscritos_programa, name='ver_inscritos_programa'),
    path('inscripciones/<int:inscripcion_id>/cambiar-estado/', views.cambiar_estado_inscripcion, name='cambiar_estado_inscripcion'),
    path('notificaciones/<int:notificacion_id>/leida/', views.marcar_notificacion_leida, name='marcar_notificacion_leida'),
    path('inscripciones/<int:inscripcion_id>/certificado/', views.descargar_certificado, name='descargar_certificado'),
]

