from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages


def login_requerido(view_func):
    """Verifica que el usuario haya iniciado sesión."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.session.get('usuario_id'):
            messages.error(request, "Debes iniciar sesión para acceder.")
            return redirect('usuarios:login')
        return view_func(request, *args, **kwargs)
    return wrapper


def solo_cliente(view_func):
    """Solo permite acceso a usuarios con rol cliente (id_rol = 1)."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.session.get('usuario_id'):
            messages.error(request, "Debes iniciar sesión para acceder.")
            return redirect('usuarios:login')
        
        rol_id = request.session.get('usuario_rol')
        if rol_id != 1:
            messages.error(request, "No tienes permiso para acceder a esta sección.")
            # Cerrar sesión para evitar acceso indebido
            request.session.flush()
            return redirect('usuarios:login')
        
        response = view_func(request, *args, **kwargs)
        # Evitar cache del navegador (botón atrás)
        response['Cache-Control'] = 'no-cache, no-store, must-revalidate, private'
        response['Pragma'] = 'no-cache'
        response['Expires'] = '0'
        return response
    return wrapper


def solo_empresa(view_func):
    """Solo permite acceso a usuarios con rol empresa (id_rol = 2)."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        print(f"[v0] solo_empresa - usuario_id: {request.session.get('usuario_id')}")
        print(f"[v0] solo_empresa - usuario_rol: {request.session.get('usuario_rol')}")
        
        if not request.session.get('usuario_id'):
            print("[v0] solo_empresa - Sin usuario_id, redirigiendo a login")
            messages.error(request, "Debes iniciar sesión para acceder.")
            return redirect('usuarios:login')
        
        rol_id = request.session.get('usuario_rol')
        if rol_id != 2:
            print(f"[v0] solo_empresa - Rol {rol_id} != 2, acceso denegado")
            messages.error(request, "No tienes permiso para acceder a esta sección.")
            request.session.flush()
            return redirect('usuarios:login')
        
        print("[v0] solo_empresa - Acceso permitido, ejecutando vista")
        response = view_func(request, *args, **kwargs)
        response['Cache-Control'] = 'no-cache, no-store, must-revalidate, private'
        response['Pragma'] = 'no-cache'
        response['Expires'] = '0'
        return response
    return wrapper


def solo_operador(view_func):
    """Solo permite acceso a usuarios con rol operador (id_rol = 3)."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.session.get('usuario_id'):
            messages.error(request, "Debes iniciar sesión para acceder.")
            return redirect('usuarios:login')
        
        rol_id = request.session.get('usuario_rol')
        if rol_id != 3:
            messages.error(request, "No tienes permiso para acceder a esta sección.")
            request.session.flush()
            return redirect('usuarios:login')
        
        response = view_func(request, *args, **kwargs)
        response['Cache-Control'] = 'no-cache, no-store, must-revalidate, private'
        response['Pragma'] = 'no-cache'
        response['Expires'] = '0'
        return response
    return wrapper


def solo_admin(view_func):
    """Solo permite acceso a administradores (id_rol = 4)."""
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.session.get('usuario_id'):
            messages.error(request, "Debes iniciar sesión para acceder.")
            return redirect('usuarios:login')
        
        rol_id = request.session.get('usuario_rol')
        if rol_id != 4:
            messages.error(request, "No tienes permiso de administrador.")
            request.session.flush()
            return redirect('usuarios:login')
        
        response = view_func(request, *args, **kwargs)
        response['Cache-Control'] = 'no-cache, no-store, must-revalidate, private'
        response['Pragma'] = 'no-cache'
        response['Expires'] = '0'
        return response
    return wrapper
