from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from solicitudes.models import Solicitud, Cotizacion
from operadores.models import Operador
from empresas.models import Empresa
from vehiculos.models import Vehiculo
from operaciones.models import Operacion
from django.utils import timezone
from notificaciones.utils import notificar_nueva_cotizacion, notificar_operador_asignado

@login_required
def dashboard_empresa(request):
    """Dashboard de empresa con solicitudes disponibles y cotizaciones enviadas"""
    empresa_estado = request.session.get('empresa_estado', 'pendiente')
    
    if empresa_estado != 'validada':
        return render(request, 'empresa/dashboard.html', {'empresa_estado': empresa_estado})
    
    empresa_id = request.session.get('empresa_id')
    
    # Solicitudes disponibles (pendientes y cotizadas que aún no han sido aceptadas)
    solicitudes = Solicitud.objects.filter(
        estado__in=['pendiente', 'cotizada']
    ).select_related('cliente', 'tipo_vehiculo', 'region_origen', 'region_destino').order_by('-fecha_creacion')
    
    solicitudes_disponibles = solicitudes.count()
    
    # Cotizaciones enviadas por esta empresa
    mis_cotizaciones = Cotizacion.objects.filter(
        empresa_id=empresa_id
    ).select_related('solicitud', 'solicitud__region_origen', 'solicitud__region_destino').order_by('-fecha_creacion')
    
    cotizaciones_enviadas = mis_cotizaciones.count()
    cotizaciones_aceptadas = mis_cotizaciones.filter(estado='aceptada').count()
    
    # Operadores activos de esta empresa
    operadores_activos = Operador.objects.filter(
        empresa_id=empresa_id,
        autorizado=True
    ).count()
    
    return render(request, 'empresa/dashboard.html', {
        'empresa_estado': empresa_estado,
        'solicitudes': solicitudes,
        'solicitudes_disponibles': solicitudes_disponibles,
        'mis_cotizaciones': mis_cotizaciones,
        'cotizaciones_enviadas': cotizaciones_enviadas,
        'cotizaciones_aceptadas': cotizaciones_aceptadas,
        'operadores_activos': operadores_activos,
    })

@login_required
def enviar_cotizacion(request, solicitud_id):
    """Vista para enviar una cotización a una solicitud"""
    solicitud = get_object_or_404(Solicitud, id_solicitud=solicitud_id)
    empresa_id = request.session.get('empresa_id')
    
    # Verificar que la empresa esté validada
    if request.session.get('empresa_estado') != 'validada':
        messages.error(request, 'Tu empresa debe estar validada para enviar cotizaciones.')
        return redirect('dashboard_empresa')
    
    # Verificar que la solicitud esté disponible para cotizar
    if solicitud.estado not in ['pendiente', 'cotizada']:
        messages.error(request, 'Esta solicitud ya no está disponible para cotizar.')
        return redirect('dashboard_empresa')
    
    # Verificar si ya envió una cotización
    if Cotizacion.objects.filter(solicitud=solicitud, empresa_id=empresa_id).exists():
        messages.warning(request, 'Ya enviaste una cotización para esta solicitud.')
        return redirect('dashboard_empresa')
    
    if request.method == 'POST':
        try:
            cotizacion = Cotizacion(
                solicitud=solicitud,
                empresa_id=empresa_id,
                monto=request.POST.get('monto'),
                tiempo_estimado=request.POST.get('tiempo_estimado', ''),
                observaciones=request.POST.get('observaciones', ''),
                estado='pendiente'
            )
            cotizacion.save()
            
            # Actualizar estado de la solicitud a 'cotizada' si estaba 'pendiente'
            if solicitud.estado == 'pendiente':
                solicitud.estado = 'cotizada'
                solicitud.save()
            
            notificar_nueva_cotizacion(cotizacion)
            
            messages.success(request, 'Cotización enviada exitosamente. El cliente podrá verla y compararla con otras ofertas.')
            return redirect('dashboard_empresa')
        except Exception as e:
            messages.error(request, f'Error al enviar cotización: {str(e)}')
    
    return render(request, 'empresa/enviar_cotizacion.html', {
        'solicitud': solicitud
    })

@login_required
def detalle_solicitud_empresa(request, solicitud_id):
    """Vista para ver detalle de una solicitud desde empresa"""
    solicitud = get_object_or_404(Solicitud, id_solicitud=solicitud_id)
    empresa_id = request.session.get('empresa_id')
    
    # Verificar si ya cotizó
    ya_cotizo = Cotizacion.objects.filter(
        solicitud=solicitud,
        empresa_id=empresa_id
    ).exists()
    
    # Otras cotizaciones (sin mostrar montos de otras empresas)
    otras_cotizaciones = Cotizacion.objects.filter(
        solicitud=solicitud
    ).select_related('empresa').exclude(empresa_id=empresa_id).order_by('fecha_creacion')
    
    return render(request, 'empresa/detalle_solicitud.html', {
        'solicitud': solicitud,
        'ya_cotizo': ya_cotizo,
        'otras_cotizaciones': otras_cotizaciones,
    })

@login_required
def asignar_operador(request, solicitud_id):
    """Vista para asignar operador a una solicitud con cotización aceptada"""
    solicitud = get_object_or_404(Solicitud, id_solicitud=solicitud_id)
    empresa_id = request.session.get('empresa_id')
    
    # Verificar que la empresa tenga una cotización aceptada
    try:
        cotizacion = Cotizacion.objects.get(
            solicitud=solicitud,
            empresa_id=empresa_id,
            estado='aceptada'
        )
    except Cotizacion.DoesNotExist:
        messages.error(request, 'No tienes una cotización aceptada para esta solicitud.')
        return redirect('dashboard_empresa')
    
    # Verificar que no esté ya asignada
    if Operacion.objects.filter(solicitud=solicitud).exists():
        messages.warning(request, 'Esta solicitud ya tiene un operador asignado.')
        return redirect('dashboard_empresa')
    
    # Obtener operadores y vehículos de la empresa
    operadores = Operador.objects.filter(
        empresa_id=empresa_id,
        autorizado=True
    ).select_related('usuario', 'categoria_licencia')
    
    vehiculos = Vehiculo.objects.filter(
        empresa_id=empresa_id
    ).select_related('tipo_vehiculo')
    
    if request.method == 'POST':
        try:
            operador_id = request.POST.get('operador_id')
            vehiculo_id = request.POST.get('vehiculo_id')
            observaciones = request.POST.get('observaciones', '')
            
            if not operador_id or not vehiculo_id:
                messages.error(request, 'Debes seleccionar un operador y un vehículo.')
                return render(request, 'empresa/asignar_operador.html', {
                    'solicitud': solicitud,
                    'cotizacion': cotizacion,
                    'operadores': operadores,
                    'vehiculos': vehiculos,
                })
            
            # Verificar que el operador y vehículo pertenezcan a la empresa
            operador = get_object_or_404(Operador, id_operador=operador_id, empresa_id=empresa_id)
            vehiculo = get_object_or_404(Vehiculo, id_vehiculo=vehiculo_id, empresa_id=empresa_id)
            
            # Crear la operación
            operacion = Operacion.objects.create(
                solicitud=solicitud,
                empresa_id=empresa_id,
                operador=operador,
                vehiculo=vehiculo,
                estado='asignada',
                observaciones=observaciones
            )
            
            # Actualizar estado de la solicitud
            solicitud.estado = 'asignada'
            solicitud.save()
            
            notificar_operador_asignado(operacion)
            
            messages.success(request, f'Operador {operador.usuario.nombre} asignado exitosamente.')
            return redirect('servicios_activos_empresa')
        
        except Exception as e:
            messages.error(request, f'Error al asignar operador: {str(e)}')
    
    return render(request, 'empresa/asignar_operador.html', {
        'solicitud': solicitud,
        'cotizacion': cotizacion,
        'operadores': operadores,
        'vehiculos': vehiculos,
    })

@login_required
def servicios_activos_empresa(request):
    """Vista para ver servicios activos de la empresa"""
    empresa_id = request.session.get('empresa_id')
    
    operaciones = Operacion.objects.filter(
        empresa_id=empresa_id,
        estado__in=['asignada', 'en_ruta_origen', 'en_carga', 'en_ruta_destino', 'en_descarga']
    ).select_related(
        'solicitud',
        'solicitud__region_origen',
        'solicitud__region_destino',
        'operador',
        'operador__usuario',
        'vehiculo',
        'vehiculo__tipo_vehiculo'
    ).order_by('-fecha_asignacion')
    
    return render(request, 'empresa/servicios_activos.html', {
        'operaciones': operaciones
    })

@login_required
def detalle_operacion_empresa(request, operacion_id):
    """Vista para ver detalle de una operación"""
    empresa_id = request.session.get('empresa_id')
    operacion = get_object_or_404(
        Operacion,
        id_operacion=operacion_id,
        empresa_id=empresa_id
    )
    
    return render(request, 'empresa/detalle_operacion.html', {
        'operacion': operacion
    })
