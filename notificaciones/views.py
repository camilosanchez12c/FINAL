from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from .models import Notificacion

@login_required
def mis_notificaciones(request):
    """Vista para ver todas las notificaciones del usuario"""
    notificaciones = Notificacion.objects.filter(usuario=request.user).order_by('-fecha_creacion')
    
    # Contar no leídas
    no_leidas = notificaciones.filter(leida=False).count()
    
    return render(request, 'notificaciones/mis_notificaciones.html', {
        'notificaciones': notificaciones,
        'no_leidas': no_leidas
    })

@login_required
def marcar_leida(request, notificacion_id):
    """Marcar una notificación como leída"""
    notificacion = get_object_or_404(Notificacion, id_notificacion=notificacion_id, usuario=request.user)
    notificacion.leida = True
    notificacion.save()
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True})
    
    if notificacion.url:
        return redirect(notificacion.url)
    return redirect('mis_notificaciones')

@login_required
def marcar_todas_leidas(request):
    """Marcar todas las notificaciones como leídas"""
    Notificacion.objects.filter(usuario=request.user, leida=False).update(leida=True)
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'success': True})
    
    return redirect('mis_notificaciones')

@login_required
def obtener_notificaciones_no_leidas(request):
    """API para obtener conteo de notificaciones no leídas"""
    count = Notificacion.objects.filter(usuario=request.user, leida=False).count()
    notificaciones = Notificacion.objects.filter(usuario=request.user, leida=False).order_by('-fecha_creacion')[:5]
    
    data = {
        'count': count,
        'notificaciones': [{
            'id': n.id_notificacion,
            'titulo': n.titulo,
            'mensaje': n.mensaje,
            'url': n.url,
            'fecha': n.fecha_creacion.strftime('%d/%m/%Y %H:%M')
        } for n in notificaciones]
    }
    
    return JsonResponse(data)
