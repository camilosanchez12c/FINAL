from .models import Notificacion

def crear_notificacion(usuario, tipo, titulo, mensaje, url=None):
    """Función auxiliar para crear notificaciones"""
    try:
        notificacion = Notificacion.objects.create(
            usuario=usuario,
            tipo=tipo,
            titulo=titulo,
            mensaje=mensaje,
            url=url
        )
        return notificacion
    except Exception as e:
        print(f"Error creando notificación: {str(e)}")
        return None

def notificar_nueva_solicitud(solicitud):
    """Notificar al cliente que su solicitud fue creada"""
    crear_notificacion(
        usuario=solicitud.cliente,
        tipo='solicitud_creada',
        titulo='Solicitud Creada',
        mensaje=f'Tu solicitud #{solicitud.id_solicitud} ha sido creada exitosamente. Las empresas comenzarán a enviar cotizaciones.',
        url=f'/solicitudes/detalle/{solicitud.id_solicitud}/'
    )

def notificar_nueva_cotizacion(cotizacion):
    """Notificar al cliente que recibió una nueva cotización"""
    crear_notificacion(
        usuario=cotizacion.solicitud.cliente,
        tipo='cotizacion_recibida',
        titulo='Nueva Cotización Recibida',
        mensaje=f'{cotizacion.empresa.razon_social} envió una cotización de ${cotizacion.monto:,.0f} para tu solicitud #{cotizacion.solicitud.id_solicitud}.',
        url=f'/solicitudes/detalle/{cotizacion.solicitud.id_solicitud}/'
    )

def notificar_cotizacion_aceptada(cotizacion):
    """Notificar a la empresa que su cotización fue aceptada"""
    try:
        usuario_empresa = cotizacion.empresa.usuario
        crear_notificacion(
            usuario=usuario_empresa,
            tipo='cotizacion_aceptada',
            titulo='Cotización Aceptada',
            mensaje=f'Tu cotización de ${cotizacion.monto:,.0f} para la solicitud #{cotizacion.solicitud.id_solicitud} fue aceptada. Asigna un operador.',
            url=f'/empresa/asignar-operador/{cotizacion.solicitud.id_solicitud}/'
        )
    except Exception as e:
        print(f"Error notificando cotización aceptada: {str(e)}")

def notificar_operador_asignado(operacion):
    """Notificar al operador y cliente sobre la asignación"""
    # Notificar al operador
    crear_notificacion(
        usuario=operacion.operador.usuario,
        tipo='operador_asignado',
        titulo='Servicio Asignado',
        mensaje=f'Se te asignó el servicio #{operacion.id_operacion}. Revisa los detalles y actualiza el estado.',
        url=f'/operador/detalle-operacion/{operacion.id_operacion}/'
    )
    
    # Notificar al cliente
    crear_notificacion(
        usuario=operacion.solicitud.cliente,
        tipo='operador_asignado',
        titulo='Operador Asignado',
        mensaje=f'{operacion.operador.usuario.nombre} fue asignado a tu servicio. Puedes ver el seguimiento en tiempo real.',
        url=f'/solicitudes/detalle/{operacion.solicitud.id_solicitud}/'
    )

def notificar_cambio_estado(operacion, estado_anterior):
    """Notificar al cliente sobre cambios de estado"""
    estados_mensaje = {
        'en_ruta_origen': 'está en ruta al punto de origen',
        'en_carga': 'está cargando la mercancía',
        'en_ruta_destino': 'está en ruta al destino',
        'en_descarga': 'está descargando la mercancía',
        'completada': 'ha completado el servicio'
    }
    
    mensaje = estados_mensaje.get(operacion.estado, 'actualizó el estado')
    
    crear_notificacion(
        usuario=operacion.solicitud.cliente,
        tipo='estado_actualizado',
        titulo='Actualización del Servicio',
        mensaje=f'El operador {operacion.operador.usuario.nombre} {mensaje}.',
        url=f'/solicitudes/detalle/{operacion.solicitud.id_solicitud}/'
    )

def notificar_servicio_completado(operacion):
    """Notificar que el servicio fue completado"""
    # Notificar al cliente
    crear_notificacion(
        usuario=operacion.solicitud.cliente,
        tipo='servicio_completado',
        titulo='Servicio Completado',
        mensaje=f'El servicio #{operacion.id_operacion} ha sido completado exitosamente.',
        url=f'/solicitudes/detalle/{operacion.solicitud.id_solicitud}/'
    )
    
    # Notificar a la empresa
    try:
        usuario_empresa = operacion.empresa.usuario
        crear_notificacion(
            usuario=usuario_empresa,
            tipo='servicio_completado',
            titulo='Servicio Completado',
            mensaje=f'El operador {operacion.operador.usuario.nombre} completó el servicio #{operacion.id_operacion}.',
            url=f'/empresa/detalle-operacion/{operacion.id_operacion}/'
        )
    except Exception as e:
        print(f"Error notificando a empresa: {str(e)}")
