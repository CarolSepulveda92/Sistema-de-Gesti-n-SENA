"""
URL configuration for Sistema de Gestión de Solicitudes Académicas.
"""
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('solicitudes.urls')),
]

admin.site.site_header = 'Gestión de Solicitudes Académicas'
admin.site.site_title = 'Panel Admin'
