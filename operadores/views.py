from django.shortcuts import render, redirect
from django.contrib import messages
from django.db import connection
from django.utils import timezone

def dashboard_operador(request):
    """Dashboard del operador con sus servicios asignados"""
    print("[v0] dashboard_operador - iniciando")
    
    usuario_id = request.session.get('usuario_id')
    if not usuario_id:
        return redirect('usuarios:login')
    
    usuario_rol = request.session.get('usuario_rol')
    print(f"[v0] Usuario ID: {usuario_id}, Rol: {usuario_rol}")
    
    if usuario_rol != 3:  # 3 = Operador
        messages.error(request, 'Acceso denegado. Solo operadores.')
        return redirect('usuarios:login')
    
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT id_operador, autorizado FROM operadores
            WHERE usuario = %s
        """, [usuario_id])
        
        operador_row = cursor.fetchone()
        if not operador_row:
            print(f"[v0] ERROR: No se encontró operador para usuario {usuario_id}")
            messages.error(request, 'Perfil de operador no encontrado.')
            return redirect('usuarios:login')
        
        operador_id, operador_autorizado = operador_row
        print(f"[v0] Operador ID: {operador_id}, Autorizado: {operador_autorizado}")
        
        cursor.execute("""
            SELECT COUNT(*) FROM operaciones
            WHERE operador = %s AND estado = 'asignada'
        """, [operador_id])
        servicios_asignados = cursor.fetchone()[0]
        print(f"[v0] Servicios asignados: {servicios_asignados}")
        
        cursor.execute("""
            SELECT COUNT(*) FROM operaciones
            WHERE operador = %s 
            AND estado IN ('en_ruta_origen', 'en_carga', 'en_ruta_destino', 'en_descarga')
        """, [operador_id])
        servicios_proceso = cursor.fetchone()[0]
        print(f"[v0] Servicios en proceso: {servicios_proceso}")
        
        cursor.execute("""
            SELECT COUNT(*) FROM operaciones
            WHERE operador = %s AND estado = 'completada'
        """, [operador_id])
        servicios_completados = cursor.fetchone()[0]
        print(f"[v0] Servicios completados: {servicios_completados}")
        
        cursor.execute("""
            SELECT op.id_operacion, op.estado, op.fecha_asignacion, op.observaciones,
                   s.id_solicitud, s.origen, s.destino, s.fecha_servicio, s.hora_servicio,
                   s.tipo_servicio, s.num_pasajeros, s.observaciones as solicitud_obs,
                   u.nombre as cliente_nombre, u.telefono as cliente_telefono,
                   v.placa, v.marca, v.modelo, v.tipo_vehiculo,
                   e.razon_social as empresa_nombre
            FROM operaciones op
            INNER JOIN solicitudes s ON op.solicitud = s.id_solicitud
            INNER JOIN usuarios u ON s.cliente = u.id_usuario
            LEFT JOIN vehiculos v ON op.vehiculo = v.id_vehiculo
            INNER JOIN empresas e ON op.empresa = e.id_empresa
            WHERE op.operador = %s
            AND op.estado IN ('asignada', 'en_ruta_origen', 'en_carga', 'en_ruta_destino', 'en_descarga')
            ORDER BY op.fecha_asignacion DESC
        """, [operador_id])
        
        columns = [col[0] for col in cursor.description]
        servicios_activos = [dict(zip(columns, row)) for row in cursor.fetchall()]
        print(f"[v0] Servicios activos encontrados: {len(servicios_activos)}")
        
        cursor.execute("""
            SELECT op.id_operacion, op.fecha_finalizacion,
                   s.id_solicitud, s.origen, s.destino, s.fecha_servicio
            FROM operaciones op
            INNER JOIN solicitudes s ON op.solicitud = s.id_solicitud
            WHERE op.operador = %s AND op.estado = 'completada'
            ORDER BY op.fecha_finalizacion DESC
            LIMIT 5
        """, [operador_id])
        
        columns = [col[0] for col in cursor.description]
        servicios_completados_lista = [dict(zip(columns, row)) for row in cursor.fetchall()]
    
    print(f"[v0] ✓ Renderizando dashboard")
    return render(request, 'operador/dashboard.html', {
        'operador_autorizado': operador_autorizado,
        'servicios_asignados': servicios_asignados,
        'servicios_proceso': servicios_proceso,
        'servicios_completados': servicios_completados,
        'total_servicios': servicios_asignados + servicios_proceso + servicios_completados,
        'servicios_activos': servicios_activos,
        'servicios_completados_lista': servicios_completados_lista,
    })

def detalle_operacion_operador(request, operacion_id):
    """Vista para ver detalle de una operación asignada al operador"""
    usuario_id = request.session.get('usuario_id')
    if not usuario_id:
        return redirect('usuarios:login')
    
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT id_operador FROM operadores WHERE usuario = %s
        """, [usuario_id])
        
        operador_row = cursor.fetchone()
        if not operador_row:
            messages.error(request, 'Perfil de operador no encontrado.')
            return redirect('usuarios:login')
        
        operador_id = operador_row[0]
        
        cursor.execute("""
            SELECT op.*,
                   s.id_solicitud, s.origen, s.destino, s.fecha_servicio,
                   s.tipo_servicio, s.num_pasajeros, s.observaciones,
                   u.nombre as cliente_nombre, u.telefono as cliente_telefono,
                   v.placa, v.marca, v.modelo,
                   e.razon_social, e.telefono_empresa
            FROM operaciones op
            INNER JOIN solicitudes s ON op.solicitud = s.id_solicitud
            INNER JOIN usuarios u ON s.cliente = u.id_usuario
            LEFT JOIN vehiculos v ON op.vehiculo = v.id_vehiculo
            INNER JOIN empresas e ON op.empresa = e.id_empresa
            WHERE op.id_operacion = %s AND op.operador = %s
        """, [operacion_id, operador_id])
        
        columns = [col[0] for col in cursor.description]
        row = cursor.fetchone()
        
        if not row:
            messages.error(request, 'Operación no encontrada.')
            return redirect('operadores:dashboard_operador')
        
        operacion = dict(zip(columns, row))
    
    return render(request, 'operador/detalle_operacion.html', {
        'operacion': operacion
    })

def actualizar_estado_operacion(request, operacion_id):
    """Vista para actualizar el estado de una operación"""
    if request.method != 'POST':
        messages.error(request, 'Método no permitido.')
        return redirect('operadores:dashboard_operador')
    
    usuario_id = request.session.get('usuario_id')
    if not usuario_id:
        return redirect('usuarios:login')
    
    nuevo_estado = request.POST.get('nuevo_estado')
    if not nuevo_estado:
        messages.error(request, 'Debes seleccionar un estado.')
        return redirect('operadores:detalle_operacion_operador', operacion_id)
    
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT id_operador FROM operadores WHERE usuario = %s
        """, [usuario_id])
        
        operador_row = cursor.fetchone()
        if not operador_row:
            messages.error(request, 'Perfil de operador no encontrado.')
            return redirect('usuarios:login')
        
        operador_id = operador_row[0]
        
        cursor.execute("""
            SELECT estado, solicitud, fecha_inicio
            FROM operaciones
            WHERE id_operacion = %s AND operador = %s
        """, [operacion_id, operador_id])
        
        row = cursor.fetchone()
        if not row:
            messages.error(request, 'Operación no encontrada.')
            return redirect('operadores:dashboard_operador')
        
        estado_actual, solicitud_id, fecha_inicio = row
        
        transiciones_validas = {
            'asignada': ['en_ruta_origen'],
            'en_ruta_origen': ['en_carga'],
            'en_carga': ['en_ruta_destino'],
            'en_ruta_destino': ['en_descarga'],
            'en_descarga': ['completada'],
        }
        
        if nuevo_estado not in transiciones_validas.get(estado_actual, []):
            messages.error(request, 'Transición de estado no válida.')
            return redirect('operadores:detalle_operacion_operador', operacion_id)
        
        print(f"[v0] Actualizando estado de {estado_actual} a {nuevo_estado}")
        
        if nuevo_estado == 'en_ruta_origen' and not fecha_inicio:
            cursor.execute("""
                UPDATE operaciones
                SET estado = %s, fecha_inicio = NOW()
                WHERE id_operacion = %s
            """, [nuevo_estado, operacion_id])
        elif nuevo_estado == 'completada':
            cursor.execute("""
                UPDATE operaciones
                SET estado = %s, fecha_finalizacion = NOW()
                WHERE id_operacion = %s
            """, [nuevo_estado, operacion_id])
            
            cursor.execute("""
                UPDATE solicitudes
                SET estado = 'completada'
                WHERE id_solicitud = %s
            """, [solicitud_id])
        else:
            cursor.execute("""
                UPDATE operaciones
                SET estado = %s
                WHERE id_operacion = %s
            """, [nuevo_estado, operacion_id])
            
            if nuevo_estado in ['en_ruta_origen', 'en_carga', 'en_ruta_destino', 'en_descarga']:
                cursor.execute("""
                    UPDATE solicitudes
                    SET estado = 'en_proceso'
                    WHERE id_solicitud = %s
                """, [solicitud_id])
    
    messages.success(request, f'Estado actualizado exitosamente a: {nuevo_estado}')
    return redirect('operadores:detalle_operacion_operador', operacion_id)
