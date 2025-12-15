from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .models import Solicitud, Cotizacion
from vehiculos.models import TipoVehiculo
from empresas.models import Region
from operaciones.models import Operacion
from notificaciones.utils import notificar_nueva_solicitud, notificar_nueva_cotizacion, notificar_cotizacion_aceptada

@login_required
def crear_solicitud(request):
    """Vista para que el cliente cree una solicitud de servicio"""
    if not request.session.get('usuario_id'):
        messages.error(request, 'Debe iniciar sesión para crear una solicitud.')
        return redirect('usuarios:login')
    
    if request.method == 'POST':
        try:
            from usuarios.models import Usuario
            cliente = Usuario.objects.get(id_usuario=request.session.get('usuario_id'))
            
            solicitud = Solicitud(
                cliente=cliente,
                tipo_servicio=request.POST.get('tipo_servicio'),
                origen=request.POST.get('origen'),
                destino=request.POST.get('destino'),
                fecha_servicio=request.POST.get('fecha_servicio'),
                hora_servicio=request.POST.get('hora_servicio'),
                num_pasajeros=request.POST.get('num_pasajeros') or 1,
                observaciones=request.POST.get('observaciones', ''),
                estado='pendiente'
            )
            
            tipo_vehiculo_id = request.POST.get('tipo_vehiculo')
            if tipo_vehiculo_id:
                solicitud.tipo_vehiculo_id = tipo_vehiculo_id
            
            solicitud.save()
            
            messages.success(request, 'Solicitud creada exitosamente. Las empresas comenzarán a enviar cotizaciones.')
            return redirect('solicitudes:mis_solicitudes')
        except Exception as e:
            messages.error(request, f'Error al crear solicitud: {str(e)}')
    
    tipos_vehiculo = TipoVehiculo.objects.all()
    
    return render(request, 'solicitudes/crear_solicitud.html', {
        'tipos_vehiculo': tipos_vehiculo,
    })

@login_required
def mis_solicitudes(request):
    """Vista para que el cliente vea sus solicitudes"""
    solicitudes = Solicitud.objects.filter(cliente=request.user).order_by('-fecha_creacion')
    
    return render(request, 'solicitudes/mis_solicitudes.html', {
        'solicitudes': solicitudes
    })

@login_required
def detalle_solicitud(request, solicitud_id):
    """Vista para ver detalle de solicitud y sus cotizaciones"""
    solicitud = get_object_or_404(Solicitud, id_solicitud=solicitud_id, cliente=request.user)
    cotizaciones = solicitud.cotizaciones.all().order_by('monto')
    
    try:
        operacion = Operacion.objects.select_related(
            'operador',
            'operador__usuario',
            'vehiculo',
            'vehiculo__tipo_vehiculo',
            'empresa'
        ).get(solicitud=solicitud)
    except Operacion.DoesNotExist:
        operacion = None
    
    return render(request, 'solicitudes/detalle_solicitud.html', {
        'solicitud': solicitud,
        'cotizaciones': cotizaciones,
        'operacion': operacion,
    })

@login_required
def cancelar_solicitud(request, solicitud_id):
    """Vista para cancelar una solicitud"""
    solicitud = get_object_or_404(Solicitud, id_solicitud=solicitud_id, cliente=request.user)
    
    if solicitud.estado in ['pendiente', 'cotizada']:
        solicitud.estado = 'cancelada'
        solicitud.save()
        messages.success(request, 'Solicitud cancelada exitosamente.')
    else:
        messages.error(request, 'No se puede cancelar esta solicitud en su estado actual.')
    
    return redirect('mis_solicitudes')

@login_required
def aceptar_cotizacion(request, cotizacion_id):
    """Vista para aceptar una cotización"""
    cotizacion = get_object_or_404(Cotizacion, id_cotizacion=cotizacion_id)
    solicitud = cotizacion.solicitud
    
    # Verificar que el usuario sea el dueño de la solicitud
    if solicitud.cliente != request.user:
        messages.error(request, 'No tiene permisos para aceptar esta cotización.')
        return redirect('mis_solicitudes')
    
    # Verificar que la solicitud esté en estado pendiente o cotizada
    if solicitud.estado not in ['pendiente', 'cotizada']:
        messages.error(request, 'Esta solicitud ya no está disponible para cotizaciones.')
        return redirect('detalle_solicitud', solicitud.id_solicitud)
    
    # Aceptar la cotización
    cotizacion.estado = 'aceptada'
    cotizacion.save()
    
    # Actualizar estado de la solicitud
    solicitud.estado = 'aceptada'
    solicitud.save()
    
    # Rechazar las demás cotizaciones
    Cotizacion.objects.filter(
        solicitud=solicitud
    ).exclude(
        id_cotizacion=cotizacion_id
    ).update(estado='rechazada')
    
    notificar_cotizacion_aceptada(cotizacion)
    
    messages.success(request, f'Cotización aceptada exitosamente. La empresa {cotizacion.empresa.razon_social} asignará un operador pronto.')
    return redirect('detalle_solicitud', solicitud.id_solicitud)
