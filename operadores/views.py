from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from operaciones.models import Operacion
from operadores.models import Operador
from django.utils import timezone
from notificaciones.utils import notificar_cambio_estado, notificar_servicio_completado

@login_required
def dashboard_operador(request):
    """Dashboard del operador con sus servicios asignados"""
    operador_autorizado = request.session.get('operador_autorizado', False)
    
    if not operador_autorizado:
        return render(request, 'operador/dashboard.html', {
            'operador_autorizado': False
        })
    
    operador_id = request.session.get('operador_id')
    
    # Servicios asignados
    servicios_asignados = Operacion.objects.filter(
        operador_id=operador_id,
        estado='asignada'
    ).count()
    
    # Servicios en proceso
    servicios_proceso = Operacion.objects.filter(
        operador_id=operador_id,
        estado__in=['en_ruta_origen', 'en_carga', 'en_ruta_destino', 'en_descarga']
    ).count()
    
    # Servicios completados
    servicios_completados = Operacion.objects.filter(
        operador_id=operador_id,
        estado='completada'
    ).count()
    
    # Total de servicios
    total_servicios = Operacion.objects.filter(operador_id=operador_id).count()
    
    # Servicios activos (asignados y en proceso)
    servicios_activos = Operacion.objects.filter(
        operador_id=operador_id,
        estado__in=['asignada', 'en_ruta_origen', 'en_carga', 'en_ruta_destino', 'en_descarga']
    ).select_related(
        'solicitud',
        'solicitud__cliente',
        'solicitud__region_origen',
        'solicitud__region_destino',
        'vehiculo',
        'vehiculo__tipo_vehiculo'
    ).order_by('-fecha_asignacion')
    
    # Servicios completados recientes
    servicios_completados_lista = Operacion.objects.filter(
        operador_id=operador_id,
        estado='completada'
    ).select_related(
        'solicitud',
        'solicitud__region_origen',
        'solicitud__region_destino'
    ).order_by('-fecha_finalizacion')[:5]
    
    return render(request, 'operador/dashboard.html', {
        'operador_autorizado': operador_autorizado,
        'servicios_asignados': servicios_asignados,
        'servicios_proceso': servicios_proceso,
        'servicios_completados': servicios_completados,
        'total_servicios': total_servicios,
        'servicios_activos': servicios_activos,
        'servicios_completados_lista': servicios_completados_lista,
    })

@login_required
def detalle_operacion_operador(request, operacion_id):
    """Vista para ver detalle de una operación asignada al operador"""
    operador_id = request.session.get('operador_id')
    operacion = get_object_or_404(
        Operacion,
        id_operacion=operacion_id,
        operador_id=operador_id
    )
    
    return render(request, 'operador/detalle_operacion.html', {
        'operacion': operacion
    })

@login_required
def actualizar_estado_operacion(request, operacion_id):
    """Vista para actualizar el estado de una operación"""
    if request.method != 'POST':
        messages.error(request, 'Método no permitido.')
        return redirect('dashboard_operador')
    
    operador_id = request.session.get('operador_id')
    operacion = get_object_or_404(
        Operacion,
        id_operacion=operacion_id,
        operador_id=operador_id
    )
    
    nuevo_estado = request.POST.get('nuevo_estado')
    
    if not nuevo_estado:
        messages.error(request, 'Debes seleccionar un estado.')
        return redirect('detalle_operacion_operador', operacion_id)
    
    # Validar transición de estado
    transiciones_validas = {
        'asignada': ['en_ruta_origen'],
        'en_ruta_origen': ['en_carga'],
        'en_carga': ['en_ruta_destino'],
        'en_ruta_destino': ['en_descarga'],
        'en_descarga': ['completada'],
    }
    
    if nuevo_estado not in transiciones_validas.get(operacion.estado, []):
        messages.error(request, 'Transición de estado no válida.')
        return redirect('detalle_operacion_operador', operacion_id)
    
    estado_anterior = operacion.estado
    
    # Actualizar estado
    operacion.estado = nuevo_estado
    
    # Si es el primer cambio de estado, guardar fecha de inicio
    if operacion.estado == 'en_ruta_origen' and not operacion.fecha_inicio:
        operacion.fecha_inicio = timezone.now()
    
    # Si se completa, guardar fecha de finalización y actualizar solicitud
    if nuevo_estado == 'completada':
        operacion.fecha_finalizacion = timezone.now()
        operacion.solicitud.estado = 'completada'
        operacion.solicitud.save()
        
        notificar_servicio_completado(operacion)
    else:
        notificar_cambio_estado(operacion, estado_anterior)
    
    # Actualizar estado de la solicitud en proceso
    if nuevo_estado in ['en_ruta_origen', 'en_carga', 'en_ruta_destino', 'en_descarga']:
        operacion.solicitud.estado = 'en_proceso'
        operacion.solicitud.save()
    
    operacion.save()
    
    messages.success(request, f'Estado actualizado a: {operacion.get_estado_display()}')
    return redirect('detalle_operacion_operador', operacion_id)
