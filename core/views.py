from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.hashers import check_password
from usuarios.models import Usuario, Rol
from empresas.models import Empresa
from operadores.models import Operador

def login_view(request):
    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        password = request.POST.get('password', '')
        rol_tab = request.POST.get('rol_tab', 'cliente')
        
        # Buscar usuario por email
        try:
            usuario = Usuario.objects.get(email=email)
        except Usuario.DoesNotExist:
            return render(request, 'core/login.html', {
                'error': 'No existe una cuenta con este correo electrónico.',
                'email': email
            })
        
        # Verificar contraseña
        if not check_password(password, usuario.password):
            return render(request, 'core/login.html', {
                'error': 'Contraseña incorrecta.',
                'email': email
            })
        
        # Verificar que el rol del usuario coincida con el tab seleccionado
        rol_usuario = usuario.rol.nombre_rol.lower() if usuario.rol else ''
        
        # Mapeo de roles permitidos por cada tab
        roles_permitidos = {
            'cliente': ['cliente'],
            'empresa': ['empresa'],
            'operador': ['operador', 'conductor'],
            'administrador': ['administrador', 'admin']
        }
        
        if rol_usuario not in roles_permitidos.get(rol_tab, []):
            mensajes_error = {
                'cliente': f'Esta cuenta está registrada como "{rol_usuario.upper()}", no como Cliente.',
                'empresa': f'Esta cuenta está registrada como "{rol_usuario.upper()}", no como Empresa.',
                'operador': f'Esta cuenta está registrada como "{rol_usuario.upper()}", no como Operador.',
                'administrador': f'Esta cuenta no tiene permisos de administrador.'
            }
            return render(request, 'core/login.html', {
                'error': mensajes_error.get(rol_tab, 'Rol no válido para esta cuenta.'),
                'email': email
            })
        
        # Verificar si usuario está activo
        if not usuario.activo:
            return render(request, 'core/login.html', {
                'error': 'Tu cuenta está desactivada. Contacta al administrador.',
                'email': email
            })
        
        # Si es empresa, verificar que esté aprobada
        if rol_tab == 'empresa':
            try:
                empresa = Empresa.objects.get(usuario=usuario)
                if empresa.estado != 'aprobado':
                    estados_msg = {
                        'pendiente': 'Tu empresa está pendiente de aprobación.',
                        'rechazado': 'Tu solicitud de empresa fue rechazada.',
                    }
                    return render(request, 'core/login.html', {
                        'error': estados_msg.get(empresa.estado, 'Tu empresa no puede operar.'),
                        'email': email
                    })
            except Empresa.DoesNotExist:
                return render(request, 'core/login.html', {
                    'error': 'No se encontró información de empresa.',
                    'email': email
                })
        
        # Si es operador, verificar estado
        if rol_tab == 'operador':
            try:
                operador = Operador.objects.get(usuario=usuario)
                if operador.estado not in ['disponible', 'activo']:
                    estados_msg = {
                        'pendiente': 'Tu cuenta está pendiente de aprobación.',
                        'inactivo': 'Tu cuenta está inactiva.',
                        'suspendido': 'Tu cuenta ha sido suspendida.',
                    }
                    return render(request, 'core/login.html', {
                        'error': estados_msg.get(operador.estado, 'No puedes iniciar sesión.'),
                        'email': email
                    })
            except Operador.DoesNotExist:
                return render(request, 'core/login.html', {
                    'error': 'No se encontró información de operador.',
                    'email': email
                })
        
        # LOGIN EXITOSO - Guardar en sesión
        request.session['usuario_id'] = usuario.id_usuario
        request.session['usuario_nombre'] = usuario.nombre
        request.session['usuario_email'] = usuario.email
        request.session['usuario_rol'] = rol_usuario
        
        # Recordarme
        if request.POST.get('recordarme'):
            request.session.set_expiry(60 * 60 * 24 * 30)  # 30 días
        else:
            request.session.set_expiry(0)  # Cierra con el navegador
        
        # Redireccionar según rol
        redirecciones = {
            'cliente': 'cliente:dashboard',
            'empresa': 'empresa:dashboard',
            'operador': 'operador:dashboard',
            'administrador': 'admin:dashboard'
        }
        
        return redirect(redirecciones.get(rol_tab, 'core:inicio'))
    
    # GET - Mostrar formulario
    return render(request, 'core/login.html')
def inicio(request):
    return render(request, 'core/inicio.html')