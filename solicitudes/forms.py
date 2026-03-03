"""
Formularios para CRUD de solicitudes y cambio de estado.
"""
from django import forms
from django.core.exceptions import ValidationError
from .models import Usuario, TipoSolicitud, EstadoSolicitud, Solicitud, ProgramaFormacion


class SolicitudForm(forms.ModelForm):
    """Formulario creación/edición de solicitud (estudiante)."""
    class Meta:
        model = Solicitud
        fields = ('tipo', 'titulo', 'descripcion', 'archivo_adjunto')
        widgets = {
            'tipo': forms.Select(attrs={'class': 'form-select'}),
            'titulo': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Título de la solicitud'}),
            'descripcion': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Describa su solicitud'}),
            'archivo_adjunto': forms.FileInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['tipo'].queryset = TipoSolicitud.objects.filter(activo=True)
        self.fields['archivo_adjunto'].required = False


class CambioEstadoForm(forms.ModelForm):
    """Formulario para que administrativo/coordinador cambie estado y añada observaciones."""
    observacion = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Observación del cambio (opcional)'})
    )

    class Meta:
        model = Solicitud
        fields = ('estado', 'observaciones_internas')
        widgets = {
            'estado': forms.Select(attrs={'class': 'form-select'}),
            'observaciones_internas': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['estado'].queryset = EstadoSolicitud.objects.all().order_by('orden')


class FiltroReporteForm(forms.Form):
    """Filtros para el módulo de reportes."""
    fecha_desde = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})
    )
    fecha_hasta = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'})
    )
    tipo = forms.ModelChoiceField(
        queryset=TipoSolicitud.objects.filter(activo=True),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    estado = forms.ModelChoiceField(
        queryset=EstadoSolicitud.objects.all().order_by('orden'),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    formato = forms.ChoiceField(
        choices=[('html', 'Ver en pantalla'), ('pdf', 'PDF'), ('xlsx', 'Excel')],
        initial='html',
        widget=forms.Select(attrs={'class': 'form-select'})
    )


class ProgramaFormacionForm(forms.ModelForm):
    """Formulario para que el Administrativo agregue programas de formación."""
    class Meta:
        model = ProgramaFormacion
        fields = (
            'codigo',
            'nombre',
            'numero_ficha',
            'fecha_inscripciones',
            'fecha_inicio',
            'fecha_fin',
            'duracion',
            'profesor_encargado',
            'cupos_disponibles',
            'titulo_obtener',
            'descripcion',
            'activo',
        )
        widgets = {
            'nombre': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Técnico en Programación de Software'}),
            'numero_ficha': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Número de ficha'}),
            'fecha_inscripciones': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'fecha_inicio': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'fecha_fin': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'duracion': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: 6 meses, 2 años'}),
            'profesor_encargado': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombre del profesor encargado'}),
            'cupos_disponibles': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'titulo_obtener': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombre del título al culminar'}),
            'codigo': forms.TextInput(attrs={'class': 'form-control','placeholder': 'Ej: PROG-001'}),
            'descripcion': forms.Textarea(attrs={'class': 'form-control','rows': 3,'placeholder': 'Descripción del programa'}),
            'activo': forms.CheckboxInput(attrs={'class': 'form-check-input'}),

        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for f in ('codigo','fecha_inscripciones', 'fecha_inicio', 'fecha_fin', 'duracion', 'profesor_encargado', 'titulo_obtener','descripcion'):
            self.fields[f].required = False
