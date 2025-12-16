from django.shortcuts import render, redirect
from django.contrib import messages
from django.db import connection

def crear_solicitud(request):
    """Vista para que el cliente cree una solicitud de servicio"""
    print("[v0] crear_solicitud view called")
    
    usuario_id = request.session.get('usuario_id')
    if not usuario_id:
        messages.error(request, 'Debe iniciar sesión para crear una solicitud.')
        return redirect('usuarios:login')
    
    if request.method == 'POST':
        try:
            with connection.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO solicitudes 
                    (cliente, tipo_servicio, origen, destino, fecha_servicio, 
                     hora_servicio, num_pasajeros, observaciones, estado, fecha_creacion)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'pendiente', NOW())
                """, [
                    usuario_id,
                    request.POST.get('tipo_servicio'),
                    request.POST.get('origen'),
                    request.POST.get('destino'),
                    request.POST.get('fecha_servicio'),
                    request.POST.get('hora_servicio'),
                    int(request.POST.get('num_pasajeros', 1)),
                    request.POST.get('observaciones', '')
                ])
            
            messages.success(request, 'Solicitud creada exitosamente. Las empresas comenzarán a enviar cotizaciones.')
            return redirect('usuarios:dashboard_cliente')
        except Exception as e:
            print(f"[v0] Error creating solicitud: {e}")
            messages.error(request, f'Error al crear solicitud: {str(e)}')
    
    return render(request, 'solicitudes/crear_solicitud.html')

def mis_solicitudes(request):
    """Vista para que el cliente vea sus solicitudes"""
    usuario_id = request.session.get('usuario_id')
    if not usuario_id:
        messages.error(request, 'Debe iniciar sesión.')
        return redirect('usuarios:login')
    
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT id_solicitud, tipo_servicio, origen, destino, 
                   fecha_servicio, hora_servicio, num_pasajeros, 
                   estado, fecha_creacion
            FROM solicitudes
            WHERE cliente = %s
            ORDER BY fecha_creacion DESC
        """, [usuario_id])
        
        columns = [col[0] for col in cursor.description]
        solicitudes = [dict(zip(columns, row)) for row in cursor.fetchall()]
    
    return render(request, 'solicitudes/mis_solicitudes.html', {
        'solicitudes': solicitudes
    })

def detalle_solicitud(request, solicitud_id):
    """Vista para ver detalle de solicitud y sus cotizaciones"""
    usuario_id = request.session.get('usuario_id')
    if not usuario_id:
        messages.error(request, 'Debe iniciar sesión.')
        return redirect('usuarios:login')
    
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT s.*, u.nombre as cliente_nombre
            FROM solicitudes s
            INNER JOIN usuarios u ON s.cliente = u.id_usuario
            WHERE s.id_solicitud = %s AND s.cliente = %s
        """, [solicitud_id, usuario_id])
        
        columns = [col[0] for col in cursor.description]
        row = cursor.fetchone()
        
        if not row:
            messages.error(request, 'Solicitud no encontrada.')
            return redirect('solicitudes:mis_solicitudes')
        
        solicitud = dict(zip(columns, row))
        
        cursor.execute("""
            SELECT c.*, e.razon_social, e.telefono_empresa, e.email_empresa
            FROM cotizaciones c
            INNER JOIN empresas e ON c.id_empresa = e.id_empresa
            WHERE c.id_solicitud = %s
            ORDER BY c.monto ASC
        """, [solicitud_id])
        
        columns = [col[0] for col in cursor.description]
        cotizaciones = [dict(zip(columns, row)) for row in cursor.fetchall()]
        
        cursor.execute("""
            SELECT op.*, 
                   o.usuario as operador_usuario_id,
                   uo.nombre as operador_nombre, uo.telefono as operador_telefono,
                   v.placa, v.marca, v.modelo,
                   e.razon_social, e.telefono_empresa
            FROM operaciones op
            INNER JOIN operadores o ON op.operador = o.id_operador
            INNER JOIN usuarios uo ON o.usuario = uo.id_usuario
            LEFT JOIN vehiculos v ON op.vehiculo = v.id_vehiculo
            INNER JOIN empresas e ON op.empresa = e.id_empresa
            WHERE op.id_solicitud = %s
        """, [solicitud_id])
        
        columns = [col[0] for col in cursor.description]
        operacion_row = cursor.fetchone()
        operacion = dict(zip(columns, operacion_row)) if operacion_row else None
    
    return render(request, 'solicitudes/detalle_solicitud.html', {
        'solicitud': solicitud,
        'cotizaciones': cotizaciones,
        'operacion': operacion,
    })

def cancelar_solicitud(request, solicitud_id):
    """Vista para cancelar una solicitud"""
    usuario_id = request.session.get('usuario_id')
    if not usuario_id:
        messages.error(request, 'Debe iniciar sesión.')
        return redirect('usuarios:login')
    
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT estado FROM solicitudes
            WHERE id_solicitud = %s AND cliente = %s
        """, [solicitud_id, usuario_id])
        
        row = cursor.fetchone()
        if not row:
            messages.error(request, 'Solicitud no encontrada.')
            return redirect('solicitudes:mis_solicitudes')
        
        estado = row[0]
        
        if estado in ['pendiente', 'cotizada']:
            cursor.execute("""
                UPDATE solicitudes
                SET estado = 'cancelada'
                WHERE id_solicitud = %s
            """, [solicitud_id])
            messages.success(request, 'Solicitud cancelada exitosamente.')
        else:
            messages.error(request, 'No se puede cancelar esta solicitud en su estado actual.')
    
    return redirect('solicitudes:mis_solicitudes')

def aceptar_cotizacion(request, cotizacion_id):
    """Vista para aceptar una cotización"""
    print(f"[v0] aceptar_cotizacion - cotizacion_id: {cotizacion_id}")
    
    usuario_id = request.session.get('usuario_id')
    if not usuario_id:
        messages.error(request, 'Debe iniciar sesión.')
        return redirect('usuarios:login')
    
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT c.id_cotizacion, c.id_solicitud, c.id_empresa, c.estado,
                   s.estado as solicitud_estado, s.cliente
            FROM cotizaciones c
            INNER JOIN solicitudes s ON c.id_solicitud = s.id_solicitud
            WHERE c.id_cotizacion = %s
        """, [cotizacion_id])
        
        row = cursor.fetchone()
        if not row:
            messages.error(request, 'Cotización no encontrada.')
            return redirect('solicitudes:mis_solicitudes')
        
        cotizacion_id_db, solicitud_id, empresa_id, cotizacion_estado, solicitud_estado, cliente_id = row
        
        # Verificar permisos
        if cliente_id != usuario_id:
            messages.error(request, 'No tiene permisos para aceptar esta cotización.')
            return redirect('solicitudes:mis_solicitudes')
        
        # Verificar estado de solicitud
        if solicitud_estado not in ['pendiente', 'cotizada']:
            messages.error(request, 'Esta solicitud ya no está disponible para cotizaciones.')
            return redirect('solicitudes:detalle_solicitud', solicitud_id)
        
        print(f"[v0] Aceptando cotización {cotizacion_id} para solicitud {solicitud_id}")
        
        cursor.execute("""
            UPDATE cotizaciones
            SET estado = 'aceptada'
            WHERE id_cotizacion = %s
        """, [cotizacion_id])
        
        cursor.execute("""
            UPDATE solicitudes
            SET estado = 'aceptada'
            WHERE id_solicitud = %s
        """, [solicitud_id])
        
        cursor.execute("""
            UPDATE cotizaciones
            SET estado = 'rechazada'
            WHERE id_solicitud = %s AND id_cotizacion != %s
        """, [solicitud_id, cotizacion_id])
        
        # Obtener razon_social de la empresa
        cursor.execute("""
            SELECT razon_social FROM empresas WHERE id_empresa = %s
        """, [empresa_id])
        razon_social = cursor.fetchone()[0]
        
        print(f"[v0] Cotización aceptada exitosamente")
    
    messages.success(request, f'Cotización aceptada exitosamente. La empresa {razon_social} asignará un operador pronto.')
    return redirect('solicitudes:detalle_solicitud', solicitud_id)
