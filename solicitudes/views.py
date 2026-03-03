"""
Vistas (Controllers) del sistema de solicitudes académicas.
Control de acceso por roles: Estudiante, Administrativo, Coordinador, Administrador.
"""
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib import messages
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView, FormView
from django.urls import reverse_lazy
from django.utils import timezone
from django.db.models import Count, Q
from django.http import HttpResponse, Http404
from django.utils.decorators import method_decorator

from .models import Usuario, Solicitud, EstadoSolicitud, TipoSolicitud, TrazabilidadSolicitud, FormacionEstudiante, ProgramaFormacion,  EstadoFormacion, Notificacion
from .forms import SolicitudForm, CambioEstadoForm, FiltroReporteForm, ProgramaFormacionForm
from django.core.mail import send_mail
from django.conf import settings as django_settings

def es_gestor_programas(user):
    """ADM o ADMIN pueden gestionar programas."""
    return user.es_administrativo or user.es_administrador


def login_view(request):
    if request.user.is_authenticated:
        return redirect('solicitudes:home')
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            next_url = request.GET.get('next', reverse_lazy('solicitudes:home'))
            return redirect(next_url)
        messages.error(request, 'Usuario o contraseña incorrectos.')
    return render(request, 'solicitudes/login.html')


def logout_view(request):
    logout(request)
    return redirect('solicitudes:login')


# --- Mixins por rol ---

class SoloEstudianteMixin(UserPassesTestMixin):
    def test_func(self):
        return self.request.user.puede_crear_solicitud()


class SoloRevisoresMixin(UserPassesTestMixin):
    def test_func(self):
        return self.request.user.puede_revisar_solicitudes()


class SoloCoordinadorAdminMixin(UserPassesTestMixin):
    def test_func(self):
        return self.request.user.puede_ver_todas_solicitudes()


class FormacionAcademicaListView(LoginRequiredMixin, SoloEstudianteMixin, ListView):
    model = FormacionEstudiante
    template_name = 'solicitudes/formacion_academica_list.html'
    context_object_name = 'formaciones'
    paginate_by = 20

    def get_queryset(self):
        return FormacionEstudiante.objects.filter(
            estudiante=self.request.user
        ).select_related('programa').order_by('-fecha_creacion')


class ProgramaFormacionListView(LoginRequiredMixin, SoloRevisoresMixin, ListView):
    model = ProgramaFormacion
    template_name = 'solicitudes/programa_formacion_list.html'
    context_object_name = 'programas'
    paginate_by = 15
    ordering = ['-fecha_inicio', 'nombre']


class ProgramaFormacionCreateView(LoginRequiredMixin, SoloRevisoresMixin, CreateView):
    model = ProgramaFormacion
    form_class = ProgramaFormacionForm
    template_name = 'solicitudes/programa_formacion_form.html'
    success_url = reverse_lazy('solicitudes:programa_formacion_list')

    def form_valid(self, form):
        if not form.instance.codigo and form.cleaned_data.get('numero_ficha'):
            form.instance.codigo = form.cleaned_data['numero_ficha']
        elif not form.instance.codigo:
            form.instance.codigo = 'PROG-%s' % (ProgramaFormacion.objects.count() + 1)
        messages.success(self.request, 'Programa de formación registrado correctamente.')
        return super().form_valid(form)


# --- Vistas principales ---

@login_required(login_url=reverse_lazy('solicitudes:login'))
def home(request):
    """Dashboard según rol."""
    user = request.user
    if user.puede_ver_todas_solicitudes():
        solicitudes = Solicitud.objects.all().select_related('tipo', 'estado', 'solicitante')[:10]
        total = Solicitud.objects.count()
        por_estado = Solicitud.objects.values('estado__nombre').annotate(total=Count('id'))
    elif user.puede_revisar_solicitudes():
        solicitudes = Solicitud.objects.all().select_related('tipo', 'estado', 'solicitante')[:10]
        total = Solicitud.objects.count()
        por_estado = Solicitud.objects.values('estado__nombre').annotate(total=Count('id'))
    else:
        solicitudes = Solicitud.objects.filter(solicitante=user).select_related('tipo', 'estado')[:10]
        total = Solicitud.objects.filter(solicitante=user).count()
        por_estado = Solicitud.objects.filter(solicitante=user).values('estado__nombre').annotate(total=Count('id'))

    return render(request, 'solicitudes/home.html', {
        'solicitudes': solicitudes,
        'total_solicitudes': total,
        'por_estado': por_estado,
    })


class SolicitudListView(LoginRequiredMixin, ListView):
    model = Solicitud
    template_name = 'solicitudes/solicitud_list.html'
    context_object_name = 'solicitudes'
    paginate_by = 15

    def get_queryset(self):
        qs = Solicitud.objects.select_related('tipo', 'estado', 'solicitante')
        if not self.request.user.puede_ver_todas_solicitudes() and not self.request.user.puede_revisar_solicitudes():
            qs = qs.filter(solicitante=self.request.user)
        tipo = self.request.GET.get('tipo')
        estado = self.request.GET.get('estado')
        if tipo:
            qs = qs.filter(tipo_id=tipo)
        if estado:
            qs = qs.filter(estado_id=estado)
        return qs.order_by('-fecha_creacion')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['tipos'] = TipoSolicitud.objects.filter(activo=True)
        ctx['estados'] = EstadoSolicitud.objects.all().order_by('orden')
        return ctx


class SolicitudDetailView(LoginRequiredMixin, DetailView):
    model = Solicitud
    template_name = 'solicitudes/solicitud_detail.html'
    context_object_name = 'solicitud'

    def get_queryset(self):
        qs = Solicitud.objects.select_related('tipo', 'estado', 'solicitante', 'revisado_por').prefetch_related('trazabilidad')
        if not self.request.user.puede_ver_todas_solicitudes() and not self.request.user.puede_revisar_solicitudes():
            qs = qs.filter(solicitante=self.request.user)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['puede_cambiar_estado'] = self.request.user.puede_cambiar_estado()
        return ctx


class SolicitudCreateView(LoginRequiredMixin, SoloEstudianteMixin, CreateView):
    model = Solicitud
    form_class = SolicitudForm
    template_name = 'solicitudes/solicitud_form.html'
    success_url = reverse_lazy('solicitudes:list')

    def form_valid(self, form):
        estado_inicial = EstadoSolicitud.objects.filter(codigo='RECIBIDA').first()
        if not estado_inicial:
            estado_inicial = EstadoSolicitud.objects.order_by('orden').first()
        form.instance.solicitante = self.request.user
        form.instance.estado = estado_inicial
        messages.success(self.request, 'Solicitud creada correctamente.')
        return super().form_valid(form)


class SolicitudUpdateView(LoginRequiredMixin, UpdateView):
    model = Solicitud
    form_class = SolicitudForm
    template_name = 'solicitudes/solicitud_form.html'
    context_object_name = 'solicitud'
    success_url = reverse_lazy('solicitudes:list')

    def get_queryset(self):
        qs = Solicitud.objects.all()
        if not self.request.user.puede_revisar_solicitudes():
            qs = qs.filter(solicitante=self.request.user)
        return qs

    def dispatch(self, request, *args, **kwargs):
        obj = self.get_object()
        if obj.estado.es_final and not request.user.puede_revisar_solicitudes():
            messages.warning(request, 'No puede editar una solicitud ya cerrada.')
            return redirect('solicitudes:detail', pk=obj.pk)
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        messages.success(self.request, 'Solicitud actualizada.')
        return super().form_valid(form)



class SolicitudDeleteView(LoginRequiredMixin, DeleteView):
    model = Solicitud
    template_name = 'solicitudes/solicitud_confirm_delete.html'
    context_object_name = 'solicitud'
    success_url = reverse_lazy('solicitudes:list')

    def get_queryset(self):
        qs = Solicitud.objects.all()
        if not self.request.user.puede_revisar_solicitudes():
            qs = qs.filter(solicitante=self.request.user)
        return qs

    def form_valid(self, form):
        messages.success(self.request, 'Solicitud eliminada.')
        return super().form_valid(form)


class SolicitudCambioEstadoView(LoginRequiredMixin, SoloRevisoresMixin, UpdateView):
    model = Solicitud
    form_class = CambioEstadoForm
    template_name = 'solicitudes/solicitud_cambio_estado.html'
    context_object_name = 'solicitud'
    success_url = reverse_lazy('solicitudes:list')

    def get_queryset(self):
        return Solicitud.objects.select_related('estado')

    def form_valid(self, form):
        form.instance.revisado_por = self.request.user
        form.instance.fecha_revision = timezone.now()

        obs = form.cleaned_data.get('observacion', '')

        # Guardar primero la solicitud
        response = super().form_valid(form)

        # Crear registro de trazabilidad
        TrazabilidadSolicitud.objects.create(
            solicitud=self.object,
            estado_nuevo=self.object.estado,
            usuario=self.request.user,
            observacion=obs
        )

        messages.success(self.request, 'Estado actualizado. Se registró en la trazabilidad.')

        return response


    def get_success_url(self):
        return reverse_lazy('solicitudes:detail', kwargs={'pk': self.object.pk})


# --- Reportes ---

@login_required
def reportes(request):
    """Módulo de reportes: filtros y exportación PDF/Excel."""
    if not request.user.puede_revisar_solicitudes():
        raise Http404()
    form = FiltroReporteForm(request.GET or None)
    solicitudes = Solicitud.objects.select_related('tipo', 'estado', 'solicitante').order_by('-fecha_creacion')
    if form.is_valid():
        if form.cleaned_data.get('fecha_desde'):
            solicitudes = solicitudes.filter(fecha_creacion__date__gte=form.cleaned_data['fecha_desde'])
        if form.cleaned_data.get('fecha_hasta'):
            solicitudes = solicitudes.filter(fecha_creacion__date__lte=form.cleaned_data['fecha_hasta'])
        if form.cleaned_data.get('tipo'):
            solicitudes = solicitudes.filter(tipo=form.cleaned_data['tipo'])
        if form.cleaned_data.get('estado'):
            solicitudes = solicitudes.filter(estado=form.cleaned_data['estado'])
        formato = form.cleaned_data.get('formato', 'html')
        if formato == 'pdf':
            return exportar_pdf(solicitudes)
        if formato == 'xlsx':
            return exportar_excel(solicitudes)
    return render(request, 'solicitudes/reportes.html', {
        'form': form,
        'solicitudes': solicitudes[:100],
        'total': solicitudes.count(),
    })


def exportar_pdf(queryset):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
    from reportlab.lib.styles import getSampleStyleSheet
    from django.http import HttpResponse
    from io import BytesIO

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    story = [Paragraph('Reporte de Solicitudes Académicas', styles['Title']), Spacer(1, 12)]
    data = [['Código', 'Título', 'Tipo', 'Estado', 'Solicitante', 'Fecha']]
    for s in queryset[:200]:
        data.append([
            s.codigo,
            (s.titulo[:30] + '...') if len(s.titulo) > 30 else s.titulo,
            s.tipo.nombre[:15] if s.tipo else '',
            s.estado.nombre if s.estado else '',
            s.solicitante.get_full_name() or s.solicitante.username,
            s.fecha_creacion.strftime('%d/%m/%Y') if s.fecha_creacion else '',
        ])
    t = Table(data, colWidths=[70, 120, 70, 60, 100, 70])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('FONTSIZE', (0, 0), (-1, 0), 9),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('FONTSIZE', (0, 1), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
    ]))
    story.append(t)
    doc.build(story)
    buffer.seek(0)
    response = HttpResponse(buffer.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = 'attachment; filename="reporte_solicitudes.pdf"'
    return response


def exportar_excel(queryset):
    import openpyxl
    from openpyxl.styles import Font, Alignment
    from django.http import HttpResponse
    from io import BytesIO

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'Solicitudes'
    headers = ['Código', 'Título', 'Tipo', 'Estado', 'Solicitante', 'Fecha creación']
    for col, h in enumerate(headers, 1):
        ws.cell(row=1, column=col, value=h)
        ws.cell(row=1, column=col).font = Font(bold=True)
    for row, s in enumerate(queryset[:500], 2):
        ws.cell(row=row, column=1, value=s.codigo)
        ws.cell(row=row, column=2, value=s.titulo[:100])
        ws.cell(row=row, column=3, value=s.tipo.nombre if s.tipo else '')
        ws.cell(row=row, column=4, value=s.estado.nombre if s.estado else '')
        ws.cell(row=row, column=5, value=s.solicitante.get_full_name() or s.solicitante.username)
        ws.cell(row=row, column=6, value=s.fecha_creacion.strftime('%d/%m/%Y %H:%M') if s.fecha_creacion else '')
    for col in range(1, 7):
        ws.column_dimensions[openpyxl.utils.get_column_letter(col)].width = 18
    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    response = HttpResponse(buffer.getvalue(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename="reporte_solicitudes.xlsx"'
    return response


# ================================
# ESTUDIANTE - Ver programas
# ================================

@login_required
def programas_disponibles(request):
    hoy = timezone.now().date()
    programas = ProgramaFormacion.objects.filter(
        activo=True,
        cupos_disponibles__gt=0
    )

    # Marcar cuáles ya tiene el estudiante
    inscritos_ids = set()
    if request.user.es_estudiante:
        inscritos_ids = set(
            FormacionEstudiante.objects.filter(
                estudiante=request.user
            ).values_list('programa_id', flat=True)
        )

    return render(request, 'programas/programas_disponibles.html', {
        'programas': programas,
        'inscritos_ids': inscritos_ids,
    })



@login_required
def inscribirse_programa(request, programa_id):
    if not request.user.es_estudiante:
        messages.error(request, "Solo los estudiantes pueden postularse.")
        return redirect('solicitudes:home')

    programa = get_object_or_404(ProgramaFormacion, id=programa_id, activo=True)

    existe = FormacionEstudiante.objects.filter(
        estudiante=request.user,
        programa=programa
    ).exists()

    if existe:
        messages.warning(request, "Ya estás postulado en este programa.")
        return redirect('solicitudes:programas_disponibles')

    if programa.cupos_disponibles <= 0:
        messages.error(request, "No hay cupos disponibles.")
        return redirect('solicitudes:programas_disponibles')

    FormacionEstudiante.objects.create(
        estudiante=request.user,
        programa=programa,
        estado=EstadoFormacion.POSTULADA
    )

    programa.cupos_disponibles -= 1
    programa.save()

    messages.success(request, f"Te postulaste a '{programa.nombre}'. El administrativo revisará tu solicitud.")
    return redirect('solicitudes:programas_disponibles')


# ================================
# ADMINISTRATIVO - Gestión
# ================================


    if not request.user.es_administrativo:
        messages.error(request, "No tienes permisos.")
        return redirect('solicitudes:home')

    programas = ProgramaFormacion.objects.all()

    return render(request, 'programas/lista_programas.html', {
        'programas': programas
    })

@login_required
def lista_programas_admin(request):
    if not es_gestor_programas(request.user):
        messages.error(request, "No tienes permisos para acceder aquí.")
        return redirect('solicitudes:home')

    programas = ProgramaFormacion.objects.annotate(
        total_postulados=Count('inscripciones'),
        postulados_pendientes=Count(
            'inscripciones',
            filter=Q(inscripciones__estado=EstadoFormacion.POSTULADA)
        )
    ).order_by('-fecha_inicio', 'nombre')

    return render(request, 'programas/lista_programas.html', {
        'programas': programas
    })


    if not request.user.es_administrativo:
        messages.error(request, "No tienes permisos.")
        return redirect('solicitudes:home')

    programa = get_object_or_404(ProgramaFormacion, id=programa_id)
    inscritos = programa.inscripciones.select_related('estudiante')

    return render(request, 'programas/admin_inscritos.html', {
        'programa': programa,
        'inscritos': inscritos
    })

@login_required
def ver_inscritos_programa(request, programa_id):
    if not es_gestor_programas(request.user):
        messages.error(request, "No tienes permisos.")
        return redirect('solicitudes:home')

    programa = get_object_or_404(ProgramaFormacion, id=programa_id)
    inscritos = programa.inscripciones.select_related('estudiante').order_by('-fecha_creacion')

    return render(request, 'programas/admin_inscritos.html', {
        'programa': programa,
        'inscritos': inscritos,
    })

# def crear_programa(request):
    if request.method == 'POST':
        form = ProgramaFormacionForm(request.POST)
        print("POST recibido")
        print(form.errors)

        if form.is_valid():
            print("Formulario válido")
            form.save()
            return redirect('solicitudes:lista_programas_admin')
        else:
            print("Formulario NO válido")
    else:
        form = ProgramaFormacionForm()

    return render(request, 'programas/crear_programas.html', {
        'form': form
    })

@login_required
def crear_programa(request):
    if not es_gestor_programas(request.user):
        messages.error(request, "No tienes permisos para crear programas.")
        return redirect('solicitudes:home')

    if request.method == 'POST':
        form = ProgramaFormacionForm(request.POST)
        if form.is_valid():
            programa = form.save(commit=False)
            # Auto-generar código si no se ingresó
            if not programa.codigo:
                if programa.numero_ficha:
                    programa.codigo = programa.numero_ficha
                else:
                    programa.codigo = f"PROG-{ProgramaFormacion.objects.count() + 1:04d}"
            programa.save()
            messages.success(request, f"Programa '{programa.nombre}' creado correctamente.")
            return redirect('solicitudes:lista_programas_admin')
    else:
        form = ProgramaFormacionForm()

    return render(request, 'programas/crear_programas.html', {'form': form})

MENSAJES_ESTADO = {
    'CUR': {
        'titulo': '¡Felicitaciones! Fuiste aceptado',
        'mensaje': 'Has sido aceptado en el programa "{programa}". Bienvenido, pronto recibirás más información.',
        'color': 'success',
    },
    'CAN': {
        'titulo': 'Postulación cancelada',
        'mensaje': 'Tu postulación al programa "{programa}" ha sido cancelada.',
        'color': 'danger',
    },
    'DES': {
        'titulo': 'Registrado como desertor',
        'mensaje': 'Has sido registrado como desertor en el programa "{programa}".',
        'color': 'secondary',
    },
    'TER': {
        'titulo': 'Programa terminado',
        'mensaje': 'Se ha marcado como terminada tu participación en el programa "{programa}".',
        'color': 'primary',
    },
    'NAP': {
        'titulo': 'No apto para el programa',
        'mensaje': 'Lamentablemente no fuiste seleccionado para el programa "{programa}".',
        'color': 'warning',
    },
}

@login_required
def cambiar_estado_inscripcion(request, inscripcion_id):
    if not es_gestor_programas(request.user):
        messages.error(request, "No tienes permisos.")
        return redirect('solicitudes:home')

    inscripcion = get_object_or_404(FormacionEstudiante, id=inscripcion_id)

    if request.method == 'POST':
        nuevo_estado = request.POST.get('estado')
        estados_validos = ['CUR', 'CAN', 'DES', 'TER', 'NAP']

        if nuevo_estado not in estados_validos:
            messages.error(request, "Estado no válido.")
            return redirect('solicitudes:ver_inscritos_programa', programa_id=inscripcion.programa.id)

        inscripcion.estado = nuevo_estado
        inscripcion.save()

        # Datos para el mensaje
        info = MENSAJES_ESTADO[nuevo_estado]
        titulo = info['titulo']
        mensaje = info['mensaje'].format(programa=inscripcion.programa.nombre)
        estudiante = inscripcion.estudiante

        # Notificación interna
        Notificacion.objects.create(
            usuario=estudiante,
            titulo=titulo,
            mensaje=mensaje,
        )

        # Correo electrónico
        if estudiante.email:
            try:
                send_mail(
                    subject=f"SENA — {titulo}",
                    message=mensaje,
                    from_email=django_settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[estudiante.email],
                    fail_silently=False,
                )
            except Exception as e:
                messages.warning(request, f"Estado actualizado, pero no se pudo enviar el correo: {e}")

        messages.success(request, f"Estado actualizado a '{inscripcion.get_estado_display()}' y estudiante notificado.")
        return redirect('solicitudes:ver_inscritos_programa', programa_id=inscripcion.programa.id)

    return redirect('solicitudes:ver_inscritos_programa', programa_id=inscripcion.programa.id)

@login_required
def marcar_notificacion_leida(request, notificacion_id):
    n = get_object_or_404(Notificacion, id=notificacion_id, usuario=request.user)
    n.leida = True
    n.save()
    return redirect('solicitudes:programas_disponibles')

# Para desargar el Certificado

@login_required
def descargar_certificado(request, inscripcion_id):
    inscripcion = get_object_or_404(
        FormacionEstudiante,
        id=inscripcion_id,
        estudiante=request.user,
        estado='CUR'  # Solo si fue aceptado
    )

    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.units import cm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
    from io import BytesIO

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=2.5*cm,
        leftMargin=2.5*cm,
        topMargin=2*cm,
        bottomMargin=2*cm
    )

    styles = getSampleStyleSheet()

    # Estilos personalizados
    estilo_titulo = ParagraphStyle(
        'titulo',
        parent=styles['Title'],
        fontSize=22,
        textColor=colors.HexColor('#1a5276'),
        spaceAfter=6,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold',
    )
    estilo_subtitulo = ParagraphStyle(
        'subtitulo',
        parent=styles['Normal'],
        fontSize=13,
        textColor=colors.HexColor('#2e86c1'),
        spaceAfter=4,
        alignment=TA_CENTER,
        fontName='Helvetica',
    )
    estilo_cuerpo = ParagraphStyle(
        'cuerpo',
        parent=styles['Normal'],
        fontSize=11,
        spaceAfter=8,
        alignment=TA_JUSTIFY,
        leading=18,
    )
    estilo_campo = ParagraphStyle(
        'campo',
        parent=styles['Normal'],
        fontSize=11,
        spaceAfter=6,
        fontName='Helvetica',
    )
    estilo_valor = ParagraphStyle(
        'valor',
        parent=styles['Normal'],
        fontSize=12,
        spaceAfter=12,
        fontName='Helvetica-Bold',
        textColor=colors.HexColor('#1a5276'),
    )
    estilo_firma = ParagraphStyle(
        'firma',
        parent=styles['Normal'],
        fontSize=10,
        alignment=TA_CENTER,
        fontName='Helvetica',
    )

    estudiante = inscripcion.estudiante
    programa = inscripcion.programa
    nombre = estudiante.get_full_name() or estudiante.username
    documento = estudiante.documento or 'No registrado'
    nombre_programa = programa.nombre
    titulo_obtener = programa.titulo_obtener or 'No especificado'
    profesor = programa.profesor_encargado or 'No especificado'
    fecha_inicio = programa.fecha_inicio.strftime('%d de %B de %Y') if programa.fecha_inicio else 'No especificada'
    fecha_fin = programa.fecha_fin.strftime('%d de %B de %Y') if programa.fecha_fin else 'No especificada'
    fecha_emision = timezone.now().strftime('%d de %B de %Y')

    contenido = []

    # Encabezado
    contenido.append(Spacer(1, 0.5*cm))
    contenido.append(Paragraph("SERVICIO NACIONAL DE APRENDIZAJE", estilo_titulo))
    contenido.append(Paragraph("SENA", estilo_subtitulo))
    contenido.append(Spacer(1, 0.3*cm))
    contenido.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor('#1a5276')))
    contenido.append(Spacer(1, 0.3*cm))
    contenido.append(Paragraph("CERTIFICADO DE ESTUDIO", estilo_titulo))
    contenido.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#2e86c1')))
    contenido.append(Spacer(1, 1*cm))

    # Cuerpo
    contenido.append(Paragraph(
        f"El SERVICIO NACIONAL DE APRENDIZAJE – SENA certifica que el siguiente estudiante "
        f"se encuentra actualmente vinculado y aceptado en uno de nuestros programas de formación:",
        estilo_cuerpo
    ))
    contenido.append(Spacer(1, 0.5*cm))

    # Datos del estudiante
    contenido.append(Paragraph("Nombre completo:", estilo_campo))
    contenido.append(Paragraph(nombre.upper(), estilo_valor))

    contenido.append(Paragraph("Documento de identidad:", estilo_campo))
    contenido.append(Paragraph(documento, estilo_valor))

    contenido.append(Paragraph("Programa de formación:", estilo_campo))
    contenido.append(Paragraph(nombre_programa, estilo_valor))

    contenido.append(Paragraph("Título a obtener:", estilo_campo))
    contenido.append(Paragraph(titulo_obtener, estilo_valor))

    contenido.append(Paragraph("Instructor encargado:", estilo_campo))
    contenido.append(Paragraph(profesor, estilo_valor))

    contenido.append(Paragraph("Fecha de inicio:", estilo_campo))
    contenido.append(Paragraph(fecha_inicio, estilo_valor))

    contenido.append(Paragraph("Fecha de finalización:", estilo_campo))
    contenido.append(Paragraph(fecha_fin, estilo_valor))

    contenido.append(Spacer(1, 0.5*cm))
    contenido.append(Paragraph(
        f"La presente certificación se expide a solicitud del interesado en la fecha: {fecha_emision}.",
        estilo_cuerpo
    ))

    contenido.append(Spacer(1, 2*cm))
    contenido.append(HRFlowable(width="40%", thickness=1, color=colors.black))
    contenido.append(Spacer(1, 0.2*cm))
    contenido.append(Paragraph("Coordinación Académica", estilo_firma))
    contenido.append(Paragraph("SENA", estilo_firma))

    doc.build(contenido)
    buffer.seek(0)

    response = HttpResponse(buffer.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="certificado_{estudiante.username}.pdf"'
    return response