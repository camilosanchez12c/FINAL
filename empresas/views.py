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
from django.db import connection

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

def enviar_cotizacion(request, solicitud_id):
    """Vista para enviar una cotización a una solicitud"""
    usuario_id = request.session.get('usuario_id')
    empresa_id = request.session.get('empresa_id')
    usuario_rol_nombre = request.session.get('usuario_rol_nombre', '').lower()
    
    print(f"[v0] === INICIO enviar_cotizacion ===")
    print(f"[v0] Solicitud ID: {solicitud_id}")
    print(f"[v0] Usuario ID: {usuario_id}")
    print(f"[v0] Empresa ID: {empresa_id}")
    print(f"[v0] Rol nombre: {usuario_rol_nombre}")
    
    # Validar que haya sesión activa
    if not usuario_id:
        print(f"[v0] ERROR: No hay usuario_id en sesión")
        messages.error(request, 'Debes iniciar sesión como empresa.')
        return redirect('usuarios:login')
    
    # Validar que sea una empresa
    if usuario_rol_nombre != 'empresa' and not empresa_id:
        print(f"[v0] ERROR: No es empresa o no tiene empresa_id")
        messages.error(request, 'Debes iniciar sesión como empresa.')
        return redirect('usuarios:login')
    
    print(f"[v0] ✓ Validaciones de sesión OK")
    
    # Obtener información de la solicitud
    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT s.id_solicitud, s.cliente, s.tipo_servicio, s.origen, s.destino, 
                       s.fecha_servicio, s.hora_servicio, s.num_pasajeros, s.tipo_vehiculo, 
                       s.observaciones, s.estado, s.fecha_creacion,
                       u.nombre as cliente_nombre, u.email as cliente_email
                FROM solicitudes s
                JOIN usuarios u ON s.cliente = u.id_usuario
                WHERE s.id_solicitud = %s
            """, [solicitud_id])
            
            row = cursor.fetchone()
            if not row:
                print(f"[v0] ERROR: No existe solicitud {solicitud_id}")
                messages.error(request, 'La solicitud no existe.')
                return redirect('usuarios:dashboard_empresa')
            
            solicitud = {
                'id_solicitud': row[0],
                'cliente': row[1],
                'tipo_servicio': row[2],
                'origen': row[3],
                'destino': row[4],
                'fecha_servicio': row[5],
                'hora_servicio': row[6],
                'num_pasajeros': row[7],
                'tipo_vehiculo': row[8],
                'observaciones': row[9],
                'estado': row[10],
                'fecha_creacion': row[11],
                'cliente_nombre': row[12],
                'cliente_email': row[13]
            }
            
            print(f"[v0] ✓ Solicitud encontrada: {solicitud['origen']} → {solicitud['destino']}")
            
    except Exception as e:
        print(f"[v0] ERROR al obtener solicitud: {str(e)}")
        messages.error(request, 'Error al cargar la solicitud.')
        return redirect('usuarios:dashboard_empresa')
    
    # Verificar que la solicitud esté disponible para cotizar
    if solicitud['estado'] not in ['pendiente', 'cotizada']:
        print(f"[v0] ERROR: Solicitud en estado '{solicitud['estado']}'")
        messages.error(request, 'Esta solicitud ya no está disponible para cotizar.')
        return redirect('usuarios:dashboard_empresa')
    
    # Verificar si ya envió una cotización
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT COUNT(*) FROM cotizaciones 
            WHERE id_solicitud = %s AND id_empresa = %s
        """, [solicitud_id, empresa_id])
        
        cotizaciones_existentes = cursor.fetchone()[0]
        if cotizaciones_existentes > 0:
            print(f"[v0] ERROR: Ya existe cotización de esta empresa")
            messages.warning(request, 'Ya enviaste una cotización para esta solicitud.')
            return redirect('usuarios:dashboard_empresa')
    
    print(f"[v0] ✓ Todas las validaciones OK")
    
    # Si es POST, procesar el formulario
    if request.method == 'POST':
        print(f"[v0] === PROCESANDO POST ===")
        try:
            monto = request.POST.get('monto')
            tiempo_estimado = request.POST.get('tiempo_estimado', '')
            observaciones = request.POST.get('observaciones', '')
            
            print(f"[v0] Monto: {monto}")
            print(f"[v0] Tiempo estimado: {tiempo_estimado}")
            
            if not monto:
                messages.error(request, 'El precio es requerido.')
                return render(request, 'empresa/enviar_cotizacion.html', {'solicitud': solicitud})
            
            # Crear la cotización
            with connection.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO cotizaciones 
                    (id_solicitud, id_empresa, monto, observaciones, tiempo_estimado, estado, fecha_creacion)
                    VALUES (%s, %s, %s, %s, %s, 'pendiente', NOW())
                """, [solicitud_id, empresa_id, monto, observaciones, tiempo_estimado])
                
                # Actualizar estado de la solicitud a 'cotizada' si estaba 'pendiente'
                if solicitud['estado'] == 'pendiente':
                    cursor.execute("""
                        UPDATE solicitudes 
                        SET estado = 'cotizada' 
                        WHERE id_solicitud = %s
                    """, [solicitud_id])
                    print(f"[v0] ✓ Solicitud actualizada a 'cotizada'")
            
            print(f"[v0] ✓ Cotización creada exitosamente")
            messages.success(request, 'Cotización enviada exitosamente. El cliente podrá verla en su dashboard.')
            return redirect('usuarios:dashboard_empresa')
            
        except Exception as e:
            print(f"[v0] ERROR al crear cotización: {str(e)}")
            import traceback
            print(f"[v0] {traceback.format_exc()}")
            messages.error(request, f'Error al enviar cotización: {str(e)}')
    
    # Mostrar el formulario
    print(f"[v0] ✓ Renderizando formulario")
    return render(request, 'empresa/enviar_cotizacion.html', {
        'solicitud': solicitud
    })

def asignar_operador(request, solicitud_id):
    """Vista para asignar operador y vehículo a una solicitud aceptada"""
    print(f"[v0] asignar_operador - solicitud_id: {solicitud_id}, method: {request.method}")
    
    usuario_id = request.session.get('usuario_id')
    empresa_id = request.session.get('empresa_id')
    
    print(f"[v0] Session - usuario_id: {usuario_id}, empresa_id: {empresa_id}")
    
    if not usuario_id or not empresa_id:
        print("[v0] ERROR: No hay sesión válida")
        messages.error(request, 'Debe iniciar sesión.')
        return redirect('usuarios:login')
    
    with connection.cursor() as cursor:
        print(f"[v0] Buscando cotización aceptada para solicitud {solicitud_id} y empresa {empresa_id}")
        
        cursor.execute("""
            SELECT s.id_solicitud, s.cliente, s.tipo_servicio, s.origen, s.destino,
                   s.fecha_servicio, s.hora_servicio, s.num_pasajeros, s.tipo_vehiculo,
                   s.observaciones, s.estado,
                   c.id_cotizacion, c.monto, c.observaciones as cotizacion_observaciones,
                   c.tiempo_estimado, u.nombre as cliente_nombre
            FROM solicitudes s
            JOIN cotizaciones c ON s.id_solicitud = c.id_solicitud
            JOIN usuarios u ON s.cliente = u.id_usuario
            WHERE s.id_solicitud = %s 
              AND c.id_empresa = %s 
              AND c.estado = 'aceptada'
        """, [solicitud_id, empresa_id])
        
        row = cursor.fetchone()
        
        if not row:
            print(f"[v0] ERROR: No se encontró cotización aceptada para solicitud {solicitud_id} y empresa {empresa_id}")
            
            cursor.execute("""
                SELECT s.id_solicitud, s.estado, c.id_cotizacion, c.estado as cotizacion_estado
                FROM solicitudes s
                LEFT JOIN cotizaciones c ON s.id_solicitud = c.id_solicitud AND c.id_empresa = %s
                WHERE s.id_solicitud = %s
            """, [empresa_id, solicitud_id])
            
            debug_row = cursor.fetchone()
            if debug_row:
                print(f"[v0] DEBUG: Solicitud existe - estado: {debug_row[1]}, cotizacion_id: {debug_row[2]}, cotizacion_estado: {debug_row[3]}")
            else:
                print(f"[v0] DEBUG: Solicitud {solicitud_id} no existe")
            
            messages.error(request, 'No tienes una cotización aceptada para esta solicitud.')
            return redirect('usuarios:dashboard_empresa')
        
        print(f"[v0] Cotización encontrada exitosamente")
        
        solicitud = {
            'id_solicitud': row[0],
            'cliente': row[1],
            'tipo_servicio': row[2],
            'origen': row[3],
            'destino': row[4],
            'fecha_servicio': row[5],
            'hora_servicio': row[6],
            'num_pasajeros': row[7],
            'tipo_vehiculo': row[8],
            'observaciones': row[9],
            'estado': row[10],
            'cliente_nombre': row[15]
        }
        
        cotizacion = {
            'id_cotizacion': row[11],
            'monto': row[12],
            'observaciones': row[13],
            'tiempo_estimado': row[14]
        }
        
        print(f"[v0] ✓ Solicitud y cotización encontradas")
        
        # Verificar que no esté ya asignada
        cursor.execute("""
            SELECT COUNT(*) FROM operaciones WHERE id_solicitud = %s
        """, [solicitud_id])
        
        if cursor.fetchone()[0] > 0:
            print(f"[v0] ERROR: Ya tiene operador asignado")
            messages.warning(request, 'Esta solicitud ya tiene un operador asignado.')
            return redirect('usuarios:dashboard_empresa')
        
        # Obtener operadores de la empresa
        cursor.execute("""
            SELECT o.id_operador, u.nombre, o.placa_vehiculo, o.categoria_licencia
            FROM operadores o
            JOIN usuarios u ON o.usuario = u.id_usuario
            WHERE o.empresa = %s AND o.autorizado = 1
            ORDER BY u.nombre
        """, [empresa_id])
        
        operadores = []
        for op_row in cursor.fetchall():
            operadores.append({
                'id_operador': op_row[0],
                'nombre': op_row[1],
                'placa_vehiculo': op_row[2],
                'categoria_licencia': op_row[3]
            })
        
        print(f"[v0] Operadores encontrados: {len(operadores)}")
        
        # Obtener vehículos de la empresa
        cursor.execute("""
            SELECT id_vehiculo, placa, marca, modelo, tipo_vehiculo
            FROM vehiculos
            WHERE empresa = %s
            ORDER BY placa
        """, [empresa_id])
        
        vehiculos = []
        for vh_row in cursor.fetchall():
            vehiculos.append({
                'id_vehiculo': vh_row[0],
                'placa': vh_row[1],
                'marca': vh_row[2],
                'modelo': vh_row[3],
                'tipo_vehiculo': vh_row[4]
            })
        
        print(f"[v0] Vehículos encontrados: {len(vehiculos)}")
        
    # Si es POST, procesar la asignación
    if request.method == 'POST':
        print(f"[v0] === PROCESANDO POST ===")
        try:
            operador_id = request.POST.get('operador_id')
            vehiculo_id = request.POST.get('vehiculo_id')
            observaciones_asignacion = request.POST.get('observaciones', '')
            
            print(f"[v0] Operador ID: {operador_id}, Vehículo ID: {vehiculo_id}")
            
            if not operador_id or not vehiculo_id:
                messages.error(request, 'Debes seleccionar un operador y un vehículo.')
                return render(request, 'empresa/asignar_operador.html', {
                    'solicitud': solicitud,
                    'cotizacion': cotizacion,
                    'operadores': operadores,
                    'vehiculos': vehiculos,
                })
            
            # Crear la operación con nombres de columnas correctos
            with connection.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO operaciones 
                    (solicitud, empresa, operador, vehiculo, estado, observaciones, fecha_asignacion)
                    VALUES (%s, %s, %s, %s, 'asignada', %s, NOW())
                """, [solicitud_id, empresa_id, operador_id, vehiculo_id, observaciones_asignacion])
                
                # Actualizar estado de la solicitud a 'en_proceso'
                cursor.execute("""
                    UPDATE solicitudes 
                    SET estado = 'en_proceso' 
                    WHERE id_solicitud = %s
                """, [solicitud_id])
                
                print(f"[v0] ✓ Operación creada y solicitud actualizada a 'en_proceso'")
            
            # Buscar el nombre del operador para el mensaje
            operador_nombre = next((op['nombre'] for op in operadores if op['id_operador'] == int(operador_id)), 'Operador')
            
            messages.success(request, f'Operador {operador_nombre} asignado exitosamente.')
            return redirect('usuarios:dashboard_empresa')
            
        except Exception as e:
            print(f"[v0] ERROR al asignar operador: {str(e)}")
            import traceback
            print(f"[v0] {traceback.format_exc()}")
            messages.error(request, f'Error al asignar operador: {str(e)}')
    
    # Mostrar formulario
    print(f"[v0] ✓ Renderizando formulario")
    return render(request, 'empresa/asignar_operador.html', {
        'solicitud': solicitud,
        'cotizacion': cotizacion,
        'operadores': operadores,
        'vehiculos': vehiculos,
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
