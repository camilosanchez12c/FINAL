from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.hashers import make_password, check_password
from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings
from datetime import timedelta
import uuid

from .models import Usuario, Rol
from .forms import (
    LoginForm, 
    RegistroClienteForm, 
    RegistroEmpresaForm, 
    RegistroOperadorForm,
    RecuperarPasswordForm,
    CambiarPasswordForm
)
from empresas.models import Empresa
from operadores.models import Operador, CategoriaLicencia
from .decorators import solo_cliente, solo_empresa, solo_operador, solo_admin
from django.contrib.auth.decorators import login_required
from solicitudes.models import Solicitud

# =====================================================
# LOGIN
# =====================================================
def login_view(request):
    if request.session.get('usuario_id'):
        return redirect_por_rol(request.session.get('usuario_rol'))
    
    form = LoginForm()
    rol_tab = request.GET.get('rol', 'cliente')
    
    if request.method == 'POST':
        form = LoginForm(request.POST)
        rol_tab = request.POST.get('rol_tab', 'cliente')
        
        if form.is_valid():
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']
            recordarme = form.cleaned_data.get('recordarme', False)
            
            # PASO 1: Verificar si el correo existe
            try:
                usuario = Usuario.objects.get(email=email)
            except Usuario.DoesNotExist:
                messages.error(request, "No existe una cuenta con este correo electrónico.")
                return render(request, 'usuarios/login.html', {'form': form, 'rol_tab': rol_tab})
            
            # PASO 2: Verificar si el correo pertenece al rol seleccionado
            rol_usuario = usuario.rol.nombre.lower() if usuario.rol else ''
            
            # Mapeo de tabs a roles permitidos
            roles_por_tab = {
                'cliente': ['cliente'],
                'empresa': ['empresa'],
                'operador': ['operador', 'conductor'],
                'administrador': ['administrador', 'admin']
            }
            
            roles_permitidos = roles_por_tab.get(rol_tab, [])
            
            if rol_usuario not in roles_permitidos:
                # El correo existe pero NO es del rol seleccionado
                nombres_rol = {
                    'cliente': 'Cliente',
                    'empresa': 'Empresa', 
                    'operador': 'Operador',
                    'administrador': 'Administrador'
                }
                rol_real = nombres_rol.get(rol_usuario, rol_usuario.capitalize())
                rol_seleccionado = nombres_rol.get(rol_tab, rol_tab.capitalize())
                
                messages.error(
                    request, 
                    f"Este correo está registrado como {rol_real}, no como {rol_seleccionado}. "
                    f"Selecciona la pestaña '{rol_real}' para ingresar."
                )
                return render(request, 'usuarios/login.html', {'form': form, 'rol_tab': rol_tab})
            
            # PASO 3: Verificar si el usuario está activo
            if not usuario.is_active:
                messages.error(request, "Tu cuenta está desactivada. Contacta al administrador.")
                return render(request, 'usuarios/login.html', {'form': form, 'rol_tab': rol_tab})
            
            # PASO 4: Verificar la contraseña
            if not check_password(password, usuario.password):
                messages.error(request, "Contraseña incorrecta.")
                return render(request, 'usuarios/login.html', {'form': form, 'rol_tab': rol_tab})
            
            # PASO 5: Todo correcto - Crear sesión
            request.session['usuario_id'] = usuario.id_usuario
            request.session['usuario_nombre'] = usuario.nombre
            request.session['usuario_email'] = usuario.email
            request.session['usuario_rol'] = usuario.rol.id_rol
            request.session['usuario_rol_nombre'] = usuario.rol.nombre
            
            # Datos adicionales según rol
            if usuario.rol.id_rol == 2:  # Empresa
                try:
                    empresa = Empresa.objects.get(usuario=usuario)
                    request.session['empresa_id'] = empresa.id_empresa
                    request.session['empresa_nombre'] = empresa.razon_social
                    request.session['empresa_estado'] = empresa.estado
                    
                    if empresa.estado != 'validada':
                        if empresa.estado == 'pendiente':
                            messages.warning(request, "Tu empresa está pendiente de aprobación por el administrador.")
                        elif empresa.estado == 'rechazada':
                            messages.error(request, "Tu solicitud de empresa fue rechazada.")
                            request.session.flush()
                            return render(request, 'usuarios/login.html', {'form': form, 'rol_tab': rol_tab})
                except Empresa.DoesNotExist:
                    pass
            
            elif usuario.rol.id_rol == 3:  # Operador
                try:
                    operador = Operador.objects.get(usuario=usuario)
                    request.session['operador_id'] = operador.id_operador
                    request.session['operador_autorizado'] = operador.autorizado
                    
                    if not operador.autorizado:
                        messages.warning(request, "Tu perfil de operador está pendiente de autorización.")
                except Operador.DoesNotExist:
                    pass
            
            # Configurar duración de sesión
            if recordarme:
                request.session.set_expiry(30 * 24 * 60 * 60)  # 30 días
            else:
                request.session.set_expiry(0)  # Se cierra al cerrar navegador
            
            messages.success(request, f"Bienvenido, {usuario.nombre}")
            return redirect_por_rol(usuario.rol.id_rol)
    
    return render(request, 'usuarios/login.html', {'form': form, 'rol_tab': rol_tab})


# =====================================================
# LOGOUT
# =====================================================
def logout_view(request):
    request.session.flush()
    messages.success(request, "Has cerrado sesión correctamente.")
    response = redirect('usuarios:login')
    # Evitar que el navegador cachee y permita volver con botón atrás
    response['Cache-Control'] = 'no-cache, no-store, must-revalidate, private'
    response['Pragma'] = 'no-cache'
    response['Expires'] = '0'
    return response


# =====================================================
# REGISTRO CLIENTE
# =====================================================
def registro_cliente(request):
    if request.session.get('usuario_id'):
        return redirect_por_rol(request.session.get('usuario_rol'))
    
    form = RegistroClienteForm()
    
    if request.method == 'POST':
        form = RegistroClienteForm(request.POST)
        
        if form.is_valid():
            try:
                rol_cliente = Rol.objects.get(nombre='cliente')
                
                usuario = Usuario.objects.create(
                    nombre=form.cleaned_data['nombre'],
                    email=form.cleaned_data['email'],
                    telefono=form.cleaned_data['telefono'],
                    password=make_password(form.cleaned_data['password']),
                    rol=rol_cliente,
                    is_active=True
                )
                
                messages.success(request, "Registro exitoso. Ya puedes iniciar sesión.")
                return redirect('usuarios:login')
            
            except Exception as e:
                messages.error(request, f"Error al registrar: {str(e)}")
    
    return render(request, 'cliente/registro.html', {'form': form})


# =====================================================
# REGISTRO EMPRESA
# =====================================================
def registro_empresa(request):
    if request.session.get('usuario_id'):
        return redirect_por_rol(request.session.get('usuario_rol'))
    
    if request.method == 'POST':
        try:
            # Validar campos requeridos
            required_fields = ['nombre', 'email', 'telefono', 'password', 'nit', 'razon_social', 
                             'representante_legal', 'direccion', 'ciudad']
            for field in required_fields:
                if not request.POST.get(field):
                    messages.error(request, f"El campo {field} es requerido")
                    return render(request, 'empresa/registro.html')
            
            # Validar que el email no exista
            if Usuario.objects.filter(email=request.POST['email']).exists():
                messages.error(request, "Este correo ya está registrado")
                return render(request, 'empresa/registro.html')
            
            rol_empresa = Rol.objects.get(nombre='empresa')
            
            # Crear usuario
            usuario = Usuario.objects.create(
                nombre=request.POST['nombre'],
                email=request.POST['email'],
                telefono=request.POST['telefono'],
                password=make_password(request.POST['password']),
                rol=rol_empresa,
                is_active=True
            )
            
            # Crear empresa vinculada
            empresa = Empresa.objects.create(
                usuario=usuario,
                nit=request.POST['nit'],
                razon_social=request.POST['razon_social'],
                nombre_comercial=request.POST.get('nombre_comercial', ''),
                direccion=request.POST['direccion'],
                ciudad=request.POST['ciudad'],
                representante_legal=request.POST['representante_legal'],
                telefono_empresa=request.POST['telefono'],
                email_empresa=request.POST['email'],
                estado='pendiente'
            )
            
            # Procesar archivos de documentos
            file_fields = [
                ('camara_comercio', 'doc_camara_comercio', 'camara_comercio_vencimiento', 'doc_camara_comercio_vencimiento'),
                ('rut', 'doc_rut', None, None),
                ('certificado_habilitacion', 'doc_certificado_habilitacion', 'certificado_habilitacion_vencimiento', 'doc_certificado_habilitacion_vencimiento'),
                ('polizas', 'doc_polizas', 'polizas_vencimiento', 'doc_polizas_vencimiento'),
                ('pesv', 'doc_plan_seguridad_vial', 'pesv_vencimiento', 'doc_plan_seguridad_vial_vencimiento'),
            ]
            
            for file_input, file_field, date_input, date_field in file_fields:
                if file_input in request.FILES:
                    file = request.FILES[file_input]
                    # Guardar archivo en media/documentos/empresas/
                    import os
                    from django.conf import settings
                    upload_dir = os.path.join(settings.MEDIA_ROOT, 'documentos', 'empresas', str(empresa.id_empresa))
                    os.makedirs(upload_dir, exist_ok=True)
                    file_path = os.path.join(upload_dir, file.name)
                    
                    with open(file_path, 'wb+') as destination:
                        for chunk in file.chunks():
                            destination.write(chunk)
                    
                    # Guardar ruta relativa
                    relative_path = os.path.join('documentos', 'empresas', str(empresa.id_empresa), file.name)
                    setattr(empresa, file_field, relative_path)
                
                # Guardar fecha de vencimiento si existe
                if date_input and date_field and request.POST.get(date_input):
                    setattr(empresa, date_field, request.POST[date_input])
            
            empresa.save()
            
            messages.success(request, "Registro exitoso. Tu empresa será validada por un administrador.")
            return redirect('usuarios:login')
        
        except Exception as e:
            messages.error(request, f"Error al registrar: {str(e)}")
            return render(request, 'empresa/registro.html')
    
    return render(request, 'empresa/registro.html')


# =====================================================
# REGISTRO OPERADOR
# =====================================================
def registro_operador(request):
    if request.session.get('usuario_id'):
        return redirect_por_rol(request.session.get('usuario_rol'))
    
    empresas = Empresa.objects.filter(estado='validada')
    categorias = CategoriaLicencia.objects.all()
    no_empresas_disponibles = empresas.count() == 0
    
    if request.method == 'POST':
        try:
            if no_empresas_disponibles:
                messages.error(request, "No hay empresas validadas disponibles. Por favor contacta al administrador.")
                return render(request, 'operador/registro.html', {
                    'empresas': empresas,
                    'categorias': categorias,
                    'no_empresas_disponibles': no_empresas_disponibles
                })
            
            required_fields = ['nombre', 'cedula', 'email', 'telefono', 'password', 'empresa', 'placa', 'categoria_licencia']
            for field in required_fields:
                if not request.POST.get(field):
                    messages.error(request, f"El campo {field} es requerido")
                    return render(request, 'operador/registro.html', {
                        'empresas': empresas,
                        'categorias': categorias,
                        'no_empresas_disponibles': no_empresas_disponibles
                    })
            
            # Validar que el email no exista
            if Usuario.objects.filter(email=request.POST['email']).exists():
                messages.error(request, "Este correo ya está registrado")
                return render(request, 'operador/registro.html', {
                    'empresas': empresas,
                    'categorias': categorias,
                    'no_empresas_disponibles': no_empresas_disponibles
                })
            
            # Validar contraseñas coincidan
            if request.POST['password'] != request.POST.get('password_confirm', ''):
                messages.error(request, "Las contraseñas no coinciden")
                return render(request, 'operador/registro.html', {
                    'empresas': empresas,
                    'categorias': categorias,
                    'no_empresas_disponibles': no_empresas_disponibles
                })
            
            # Validar al menos 4 imágenes
            imagenes_count = sum(1 for i in range(1, 5) if f'imagen_vehiculo_{i}' in request.FILES)
            if imagenes_count < 4:
                messages.error(request, "Debes subir al menos 4 imágenes del vehículo")
                return render(request, 'operador/registro.html', {
                    'empresas': empresas,
                    'categorias': categorias,
                    'no_empresas_disponibles': no_empresas_disponibles
                })
            
            rol_operador = Rol.objects.get(nombre='operador')
            empresa = Empresa.objects.get(id_empresa=request.POST['empresa'])
            categoria = CategoriaLicencia.objects.get(id_categoria=request.POST['categoria_licencia'])
            
            # Crear usuario
            usuario = Usuario.objects.create(
                nombre=request.POST['nombre'],
                cedula=request.POST['cedula'],
                email=request.POST['email'],
                telefono=request.POST['telefono'],
                password=make_password(request.POST['password']),
                rol=rol_operador,
                is_active=True
            )
            
            operador = Operador.objects.create(
                usuario=usuario,
                empresa=empresa,
                categoria_licencia=categoria,
                placa_vehiculo=request.POST['placa'].upper(),
                autorizado=False  # Requiere aprobación
            )
            
            import os
            from django.conf import settings
            upload_dir = os.path.join(settings.MEDIA_ROOT, 'vehiculos', str(operador.id_operador))
            os.makedirs(upload_dir, exist_ok=True)
            
            imagen_fields = [
                ('imagen_vehiculo_1', 'vehiculo_foto_frontal'),
                ('imagen_vehiculo_2', 'vehiculo_foto_trasera'),
                ('imagen_vehiculo_3', 'vehiculo_foto_lateral_izq'),
                ('imagen_vehiculo_4', 'vehiculo_foto_lateral_der'),
            ]
            
            for file_input, file_field in imagen_fields:
                if file_input in request.FILES:
                    file = request.FILES[file_input]
                    file_path = os.path.join(upload_dir, file.name)
                    
                    with open(file_path, 'wb+') as destination:
                        for chunk in file.chunks():
                            destination.write(chunk)
                    
                    relative_path = os.path.join('vehiculos', str(operador.id_operador), file.name)
                    setattr(operador, file_field, relative_path)
            
            upload_dir_docs = os.path.join(settings.MEDIA_ROOT, 'documentos', 'operadores', str(operador.id_operador))
            os.makedirs(upload_dir_docs, exist_ok=True)
            
            doc_fields = [
                ('soat', 'doc_soat', 'soat_vencimiento', 'doc_soat_vencimiento'),
                ('tecnomecanica', 'doc_tecnomecanica', 'tecnomecanica_vencimiento', 'doc_tecnomecanica_vencimiento'),
                ('polizas', 'doc_polizas', 'polizas_vencimiento', 'doc_polizas_vencimiento'),
                ('arl', 'doc_arl', 'arl_vencimiento', 'doc_arl_vencimiento'),
            ]
            
            for file_input, file_field, date_input, date_field in doc_fields:
                if file_input in request.FILES:
                    file = request.FILES[file_input]
                    file_path = os.path.join(upload_dir_docs, file.name)
                    
                    with open(file_path, 'wb+') as destination:
                        for chunk in file.chunks():
                            destination.write(chunk)
                    
                    relative_path = os.path.join('documentos', 'operadores', str(operador.id_operador), file.name)
                    setattr(operador, file_field, relative_path)
                
                if request.POST.get(date_input):
                    setattr(operador, date_field, request.POST[date_input])
            
            operador.save()
            
            messages.success(request, "Registro exitoso. Tu perfil será validado por un administrador.")
            return redirect('usuarios:login')
        
        except Exception as e:
            messages.error(request, f"Error al registrar: {str(e)}")
            return render(request, 'operador/registro.html', {
                'empresas': empresas,
                'categorias': categorias,
                'no_empresas_disponibles': no_empresas_disponibles
            })
    
    return render(request, 'operador/registro.html', {
        'empresas': empresas,
        'categorias': categorias,
        'no_empresas_disponibles': no_empresas_disponibles
    })


# =====================================================
# RECUPERAR CONTRASEÑA
# =====================================================
def recuperar_password(request):
    form = RecuperarPasswordForm()
    
    if request.method == 'POST':
        form = RecuperarPasswordForm(request.POST)
        
        if form.is_valid():
            email = form.cleaned_data['email']
            
            try:
                usuario = Usuario.objects.get(email=email)
                
                # Generar token
                token = str(uuid.uuid4())
                usuario.token_recuperacion = token
                usuario.fecha_token = timezone.now()
                usuario.save()
                
                # Enviar email
                enlace = f"{request.scheme}://{request.get_host()}/usuarios/restablecer/{token}/"
                
                try:
                    send_mail(
                        subject='Recuperar contraseña - TEN Transportes',
                        message=f'Haz clic en el siguiente enlace para restablecer tu contraseña:\n\n{enlace}\n\nEste enlace expira en 24 horas.',
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        recipient_list=[email],
                        fail_silently=False,
                    )
                    messages.success(request, "Te hemos enviado un correo con las instrucciones.")
                except Exception:
                    messages.warning(request, f"No se pudo enviar el correo. Usa este enlace: {enlace}")
                
                return redirect('usuarios:login')
            
            except Usuario.DoesNotExist:
                messages.error(request, "No existe una cuenta con ese correo.")
    
    return render(request, 'usuarios/recuperar_password.html', {'form': form})


def restablecer_password(request, token):
    try:
        usuario = Usuario.objects.get(token_recuperacion=token)
        
        # Verificar que el token no haya expirado (24 horas)
        if usuario.fecha_token:
            tiempo_limite = usuario.fecha_token + timedelta(hours=24)
            if timezone.now() > tiempo_limite:
                messages.error(request, "El enlace ha expirado. Solicita uno nuevo.")
                return redirect('usuarios:recuperar_password')
        
        form = CambiarPasswordForm()
        
        if request.method == 'POST':
            form = CambiarPasswordForm(request.POST)
            
            if form.is_valid():
                usuario.password = make_password(form.cleaned_data['password'])
                usuario.token_recuperacion = None
                usuario.fecha_token = None
                usuario.save()
                
                messages.success(request, "Contraseña actualizada. Ya puedes iniciar sesión.")
                return redirect('usuarios:login')
        
        return render(request, 'usuarios/restablecer_password.html', {'form': form, 'token': token})
    
    except Usuario.DoesNotExist:
        messages.error(request, "Enlace inválido.")
        return redirect('usuarios:login')


# =====================================================
# DASHBOARDS (Vistas protegidas básicas)
# =====================================================


@solo_cliente
def dashboard_cliente(request):
    usuario_id = request.session.get('usuario_id')
    
    filtro_estado = request.GET.get('filtro', 'todos')
    
    solicitudes_aceptadas = Solicitud.objects.filter(
        cliente_id=usuario_id,
        estado='aceptada'
    ).count()
    
    solicitudes_pendientes = Solicitud.objects.filter(
        cliente_id=usuario_id,
        estado='pendiente'
    ).count()
    
    solicitudes_proceso = Solicitud.objects.filter(
        cliente_id=usuario_id,
        estado__in=['asignada', 'en_proceso']
    ).count()
    
    solicitudes_completadas = Solicitud.objects.filter(
        cliente_id=usuario_id,
        estado='completada'
    ).count()
    
    if filtro_estado == 'aceptadas':
        solicitudes_recientes = Solicitud.objects.filter(
            cliente_id=usuario_id,
            estado='aceptada'
        ).order_by('-fecha_creacion')[:10]
    elif filtro_estado == 'pendientes':
        solicitudes_recientes = Solicitud.objects.filter(
            cliente_id=usuario_id,
            estado='pendiente'
        ).order_by('-fecha_creacion')[:10]
    elif filtro_estado == 'proceso':
        solicitudes_recientes = Solicitud.objects.filter(
            cliente_id=usuario_id,
            estado__in=['asignada', 'en_proceso']
        ).order_by('-fecha_creacion')[:10]
    elif filtro_estado == 'completadas':
        solicitudes_recientes = Solicitud.objects.filter(
            cliente_id=usuario_id,
            estado='completada'
        ).order_by('-fecha_creacion')[:10]
    else:  # todos
        solicitudes_recientes = Solicitud.objects.filter(
            cliente_id=usuario_id
        ).order_by('-fecha_creacion')[:10]
    
    return render(request, 'cliente/dashboard.html', {
        'solicitudes_aceptadas': solicitudes_aceptadas,
        'solicitudes_pendientes': solicitudes_pendientes,
        'solicitudes_proceso': solicitudes_proceso,
        'solicitudes_completadas': solicitudes_completadas,
        'solicitudes_recientes': solicitudes_recientes,
        'filtro_actual': filtro_estado,
    })


@solo_empresa
def dashboard_empresa(request):
    empresa_estado = request.session.get('empresa_estado', 'pendiente')
    return render(request, 'empresa/dashboard.html', {'empresa_estado': empresa_estado})


@solo_operador
def dashboard_operador(request):
    operador_autorizado = request.session.get('operador_autorizado', False)
    return render(request, 'operador/dashboard.html', {'operador_autorizado': operador_autorizado})


# =====================================================
# PANEL DE ADMINISTRADOR
# =====================================================


@solo_admin
def dashboard_admin(request):
    """Dashboard principal del administrador con resumen de pendientes."""
    
    # Contar empresas
    empresas_pendientes = Empresa.objects.filter(estado='pendiente').select_related('usuario')
    empresas_pendientes_count = empresas_pendientes.count()
    empresas_validadas_count = Empresa.objects.filter(estado='validada').count()
    
    # Contar operadores
    operadores_pendientes = Operador.objects.filter(autorizado=False).select_related('usuario', 'categoria_licencia').order_by('-fecha_creacion')
    operadores_pendientes_count = operadores_pendientes.count()
    operadores_activos_count = Operador.objects.filter(autorizado=True).count()
    
    context = {
        'empresas_pendientes': empresas_pendientes[:5],
        'empresas_pendientes_count': empresas_pendientes_count,
        'empresas_validadas_count': empresas_validadas_count,
        'operadores_pendientes': operadores_pendientes[:5],
        'operadores_pendientes_count': operadores_pendientes_count,
        'operadores_activos_count': operadores_activos_count,
    }
    
    return render(request, 'administrador/dashboard.html', context)


@solo_admin
def admin_empresas_pendientes(request):
    """Lista completa de empresas pendientes."""
    empresas = Empresa.objects.filter(estado='pendiente').select_related('usuario').order_by('-fecha_creacion')
    return render(request, 'administrador/empresas_pendientes.html', {'empresas': empresas})


@solo_admin
def admin_operadores_pendientes(request):
    """Lista completa de operadores pendientes."""
    operadores = Operador.objects.filter(autorizado=False).select_related('usuario', 'categoria_licencia').order_by('-fecha_creacion')
    return render(request, 'administrador/operadores_pendientes.html', {'operadores': operadores})


@solo_admin
def admin_aprobar_empresa(request, empresa_id):
    """Aprobar una empresa."""
    if request.method == 'POST':
        try:
            empresa = Empresa.objects.get(id_empresa=empresa_id)
            admin_usuario = Usuario.objects.get(id_usuario=request.session.get('usuario_id'))
            empresa.estado = 'validada'
            empresa.validado_por = admin_usuario
            empresa.fecha_validacion = timezone.now()
            empresa.save()
            messages.success(request, f'Empresa "{empresa.razon_social}" validada correctamente.')
        except Empresa.DoesNotExist:
            messages.error(request, 'Empresa no encontrada.')
    return redirect('usuarios:dashboard_admin')


@solo_admin
def admin_rechazar_empresa(request, empresa_id):
    """Rechazar una empresa."""
    if request.method == 'POST':
        try:
            empresa = Empresa.objects.get(id_empresa=empresa_id)
            admin_usuario = Usuario.objects.get(id_usuario=request.session.get('usuario_id'))
            empresa.estado = 'rechazada'
            empresa.validado_por = admin_usuario
            empresa.fecha_validacion = timezone.now()
            empresa.motivo_rechazo = request.POST.get('motivo', 'Rechazado por el administrador')
            empresa.save()
            messages.success(request, f'Empresa "{empresa.razon_social}" rechazada.')
        except Empresa.DoesNotExist:
            messages.error(request, 'Empresa no encontrada.')
    return redirect('usuarios:dashboard_admin')


@solo_admin
def admin_aprobar_operador(request, operador_id):
    """Autorizar un operador."""
    if request.method == 'POST':
        try:
            operador = Operador.objects.get(id_operador=operador_id)
            operador.autorizado = True
            operador.save()
            messages.success(request, f'Operador "{operador.usuario.nombre}" autorizado correctamente.')
        except Operador.DoesNotExist:
            messages.error(request, 'Operador no encontrado.')
    return redirect('usuarios:dashboard_admin')


@solo_admin
def admin_rechazar_operador(request, operador_id):
    """Rechazar un operador."""
    if request.method == 'POST':
        try:
            operador = Operador.objects.get(id_operador=operador_id)
            # Opcionalmente podrías desactivar el usuario o marcarlo como rechazado
            operador.usuario.is_active = False
            operador.usuario.save()
            operador.delete()  # O simplemente dejarlo con autorizado=False
            messages.success(request, f'Operador rechazado correctamente.')
        except Operador.DoesNotExist:
            messages.error(request, 'Operador no encontrado.')
    return redirect('usuarios:dashboard_admin')

@solo_admin
def admin_ver_documentos_empresa(request, empresa_id):
    """Vista para ver todos los documentos de una empresa."""
    try:
        empresa = Empresa.objects.select_related('usuario').get(id_empresa=empresa_id)
        return render(request, 'administrador/documentos_empresa.html', {'empresa': empresa})
    except Empresa.DoesNotExist:
        messages.error(request, 'Empresa no encontrada.')
        return redirect('usuarios:dashboard_admin')

@solo_admin
def admin_ver_documentos_operador(request, operador_id):
    """Vista para ver todos los documentos de un operador."""
    try:
        operador = Operador.objects.select_related('usuario', 'empresa', 'categoria_licencia').get(id_operador=operador_id)
        return render(request, 'administrador/documentos_operador.html', {'operador': operador})
    except Operador.DoesNotExist:
        messages.error(request, 'Operador no encontrado.')
        return redirect('usuarios:dashboard_admin')

@solo_admin
def admin_empresas_validadas(request):
    """Lista completa de empresas validadas."""
    empresas = Empresa.objects.filter(estado='validada').select_related('usuario', 'validado_por').order_by('-fecha_validacion')
    return render(request, 'administrador/empresas_validadas.html', {'empresas': empresas})


@solo_admin
def admin_operadores_autorizados(request):
    """Lista completa de operadores autorizados."""
    operadores = Operador.objects.filter(autorizado=True).select_related('usuario', 'empresa', 'categoria_licencia', 'autorizado_por').order_by('-fecha_autorizacion')
    return render(request, 'administrador/operadores_autorizados.html', {'operadores': operadores})

def redirect_por_rol(rol_id):
    """Redirige al dashboard correspondiente según el rol."""
    if rol_id == 1:
        return redirect('usuarios:dashboard_cliente')
    elif rol_id == 2:
        return redirect('usuarios:dashboard_empresa')
    elif rol_id == 3:
        return redirect('usuarios:dashboard_operador')
    elif rol_id == 4:
        return redirect('usuarios:dashboard_admin')
    else:
        return redirect('core:inicio')
