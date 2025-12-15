from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .models import Solicitud, Cotizacion
from vehiculos.models import TipoVehiculo
from empresas.models import Region
from operaciones.models import Operacion
from notificaciones.utils import notificar_nueva_solicitud, notificar_nueva_cotizacion, notificar_cotizacion_aceptada

def crear_solicitud(request):
    """Vista para que el cliente cree una solicitud de servicio"""
    print("[v0] crear_solicitud view called")
    print(f"[v0] Method: {request.method}")
    print(f"[v0] Session usuario_id: {request.session.get('usuario_id')}")
    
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
                num_pasajeros=int(request.POST.get('num_pasajeros', 1)),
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

def mis_solicitudes(request):
    """Vista para que el cliente vea sus solicitudes"""
    if not request.session.get('usuario_id'):
        messages.error(request, 'Debe iniciar sesión.')
        return redirect('usuarios:login')
    
    from usuarios.models import Usuario
    cliente = Usuario.objects.get(id_usuario=request.session.get('usuario_id'))
    solicitudes = Solicitud.objects.filter(cliente=cliente).order_by('-fecha_creacion')
    
    return render(request, 'solicitudes/mis_solicitudes.html', {
        'solicitudes': solicitudes
    })

def detalle_solicitud(request, solicitud_id):
    """Vista para ver detalle de solicitud y sus cotizaciones"""
    if not request.session.get('usuario_id'):
        messages.error(request, 'Debe iniciar sesión.')
        return redirect('usuarios:login')
    
    from usuarios.models import Usuario
    cliente = Usuario.objects.get(id_usuario=request.session.get('usuario_id'))
    solicitud = get_object_or_404(Solicitud, id_solicitud=solicitud_id, cliente=cliente)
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

def cancelar_solicitud(request, solicitud_id):
    """Vista para cancelar una solicitud"""
    if not request.session.get('usuario_id'):
        messages.error(request, 'Debe iniciar sesión.')
        return redirect('usuarios:login')
    
    from usuarios.models import Usuario
    cliente = Usuario.objects.get(id_usuario=request.session.get('usuario_id'))
    solicitud = get_object_or_404(Solicitud, id_solicitud=solicitud_id, cliente=cliente)
    
    if solicitud.estado in ['pendiente', 'cotizada']:
        solicitud.estado = 'cancelada'
        solicitud.save()
        messages.success(request, 'Solicitud cancelada exitosamente.')
    else:
        messages.error(request, 'No se puede cancelar esta solicitud en su estado actual.')
    
    return redirect('mis_solicitudes')

def aceptar_cotizacion(request, cotizacion_id):
    """Vista para aceptar una cotización"""
    if not request.session.get('usuario_id'):
        messages.error(request, 'Debe iniciar sesión.')
        return redirect('usuarios:login')
    
    from usuarios.models import Usuario
    cliente = Usuario.objects.get(id_usuario=request.session.get('usuario_id'))
    cotizacion = get_object_or_404(Cotizacion, id_cotizacion=cotizacion_id)
    solicitud = cotizacion.solicitud
    
    # Verificar que el usuario sea el dueño de la solicitud
    if solicitud.cliente != cliente:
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
