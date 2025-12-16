from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.hashers import make_password, check_password
from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings
from datetime import timedelta
import uuid
from django.db import connection # Importar connection para SQL directo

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
                        messages.warning(request, "Tu empresa está pendiente de aprobación por el administrador.")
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


def dashboard_cliente(request):
    usuario_id = request.session.get('usuario_id')
    
    if not usuario_id:
        return redirect('usuarios:login')
    
    filtro_estado = request.GET.get('filtro', 'todos')
    
    print(f"[v0] dashboard_cliente - usuario_id: {usuario_id}, filtro: {filtro_estado}")
    
    with connection.cursor() as cursor:
        # Contar solicitudes por estado
        cursor.execute("""
            SELECT COUNT(*) FROM solicitudes 
            WHERE cliente = %s AND estado = 'aceptada'
        """, [usuario_id])
        solicitudes_aceptadas = cursor.fetchone()[0]
        
        cursor.execute("""
            SELECT COUNT(*) FROM solicitudes 
            WHERE cliente = %s AND estado = 'pendiente'
        """, [usuario_id])
        solicitudes_pendientes = cursor.fetchone()[0]
        
        cursor.execute("""
            SELECT COUNT(*) FROM solicitudes 
            WHERE cliente = %s AND estado = 'cotizada'
        """, [usuario_id])
        solicitudes_cotizadas = cursor.fetchone()[0]
        
        cursor.execute("""
            SELECT COUNT(*) FROM solicitudes 
            WHERE cliente = %s AND estado IN ('asignada', 'en_proceso')
        """, [usuario_id])
        solicitudes_proceso = cursor.fetchone()[0]
        
        cursor.execute("""
            SELECT COUNT(*) FROM solicitudes 
            WHERE cliente = %s AND estado = 'completada'
        """, [usuario_id])
        solicitudes_completadas = cursor.fetchone()[0]
        
        if filtro_estado == 'aceptadas':
            cursor.execute("""
                SELECT id_solicitud, origen, destino, fecha_servicio, 
                       estado, fecha_creacion, tipo_vehiculo
                FROM solicitudes 
                WHERE cliente = %s AND estado = 'aceptada'
                ORDER BY fecha_creacion DESC 
                LIMIT 10
            """, [usuario_id])
        elif filtro_estado == 'pendientes':
            cursor.execute("""
                SELECT id_solicitud, origen, destino, fecha_servicio, 
                       estado, fecha_creacion, tipo_vehiculo
                FROM solicitudes 
                WHERE cliente = %s AND estado = 'pendiente'
                ORDER BY fecha_creacion DESC 
                LIMIT 10
            """, [usuario_id])
        elif filtro_estado == 'cotizadas':
            cursor.execute("""
                SELECT s.id_solicitud, s.origen, s.destino, s.fecha_servicio, 
                       s.estado, s.fecha_creacion, s.tipo_vehiculo,
                       MIN(c.monto) as precio_minimo,
                       COUNT(c.id_cotizacion) as num_cotizaciones
                FROM solicitudes s
                LEFT JOIN cotizaciones c ON s.id_solicitud = c.id_solicitud
                WHERE s.cliente = %s AND s.estado = 'cotizada'
                GROUP BY s.id_solicitud
                ORDER BY s.fecha_creacion DESC 
                LIMIT 10
            """, [usuario_id])
        elif filtro_estado == 'proceso':
            cursor.execute("""
                SELECT id_solicitud, origen, destino, fecha_servicio, 
                       estado, fecha_creacion, tipo_vehiculo
                FROM solicitudes 
                WHERE cliente = %s AND estado IN ('asignada', 'en_proceso')
                ORDER BY fecha_creacion DESC 
                LIMIT 10
            """, [usuario_id])
        elif filtro_estado == 'completadas':
            cursor.execute("""
                SELECT id_solicitud, origen, destino, fecha_servicio, 
                       estado, fecha_creacion, tipo_vehiculo
                FROM solicitudes 
                WHERE cliente = %s AND estado = 'completada'
                ORDER BY fecha_creacion DESC 
                LIMIT 10
            """, [usuario_id])
        else:  # todos
            cursor.execute("""
                SELECT id_solicitud, origen, destino, fecha_servicio, 
                       estado, fecha_creacion, tipo_vehiculo
                FROM solicitudes 
                WHERE cliente = %s
                ORDER BY fecha_creacion DESC 
                LIMIT 10
            """, [usuario_id])
        
        columns = [col[0] for col in cursor.description]
        solicitudes_recientes = [
            dict(zip(columns, row))
            for row in cursor.fetchall()
        ]
    
    print(f"[v0] Solicitudes encontradas con filtro '{filtro_estado}': {len(solicitudes_recientes)}")
    
    return render(request, 'cliente/dashboard.html', {
        'solicitudes_aceptadas': solicitudes_aceptadas,
        'solicitudes_pendientes': solicitudes_pendientes,
        'solicitudes_cotizadas': solicitudes_cotizadas,
        'solicitudes_proceso': solicitudes_proceso,
        'solicitudes_completadas': solicitudes_completadas,
        'solicitudes_recientes': solicitudes_recientes,
        'filtro_actual': filtro_estado,
    })


def dashboard_empresa(request):
    print("[v0] Dashboard empresa - iniciando")
    usuario_id = request.session.get('usuario_id')
    empresa_id = request.session.get('empresa_id')
    print(f"[v0] Usuario ID: {usuario_id}, Empresa ID: {empresa_id}")
    
    if not usuario_id:
        print("[v0] No hay usuario_id en sesión, redirigiendo a login")
        return redirect('usuarios:login')

    if not empresa_id:
        print("[v0] No hay empresa_id en sesión, buscando en base de datos...")
        try:
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT id_empresa, razon_social, nit, direccion, telefono_empresa, email_empresa, estado
                    FROM empresas
                    WHERE usuario = %s
                """, [usuario_id])
                empresa_row = cursor.fetchone()
            
            if not empresa_row:
                print(f"[v0] Empresa no encontrada para usuario_id={usuario_id}")
                messages.error(request, "No se encontró información de la empresa.")
                return redirect('usuarios:login')
            
            empresa_id = empresa_row[0]
            request.session['empresa_id'] = empresa_id
            print(f"[v0] Empresa encontrada: ID={empresa_id}")
        except Exception as e:
            print(f"[v0] Error al buscar empresa: {e}")
            messages.error(request, "Error al cargar información de la empresa.")
            return redirect('usuarios:login')

    try:
        with connection.cursor() as cursor:
            # Cargar datos de la empresa
            cursor.execute("""
                SELECT id_empresa, razon_social, nit, direccion, telefono_empresa, email_empresa, estado
                FROM empresas
                WHERE id_empresa = %s
            """, [empresa_id])
            empresa_row = cursor.fetchone()
        
        if not empresa_row:
            print(f"[v0] Empresa no encontrada para empresa_id={empresa_id}")
            messages.error(request, "No se encontró información de la empresa.")
            return redirect('usuarios:login')
        
        empresa = {
            'id_empresa': empresa_row[0],
            'razon_social': empresa_row[1],
            'nit': empresa_row[2],
            'direccion': empresa_row[3],
            'telefono': empresa_row[4],
            'email': empresa_row[5],
            'estado': empresa_row[6],
        }
        
        print(f"[v0] Empresa encontrada: {empresa['razon_social']}, Estado: {empresa['estado']}")
        
        # Actualizar el estado en la sesión
        request.session['empresa_estado'] = empresa['estado']
        request.session['empresa_nombre'] = empresa['razon_social']
        request.session['empresa_id'] = empresa['id_empresa']
        request.session.modified = True
        
        # Obtener el filtro activo (por defecto 'disponibles')
        filtro = request.GET.get('filtro', 'disponibles')
        
        context = {
            'empresa_estado': empresa['estado'],
            'empresa': empresa,
            'filtro_activo': filtro,
            'solicitudes_disponibles_count': 0,
            'cotizaciones_pendientes_count': 0,
            'servicios_asignar_count': 0,
            'operadores_disponibles_count': 0,
            'solicitudes_lista': [],
            'cotizaciones_lista': [],
            'servicios_lista': [],
            'operadores_lista': [],
        }
        
        # Solo cargar datos si está validada
        if empresa['estado'] == 'validada':
            try:
                with connection.cursor() as cursor:
                    cursor.execute("SELECT COUNT(*) FROM solicitudes WHERE estado = 'pendiente'")
                    solicitudes_disponibles_count = cursor.fetchone()[0]
                    
                    cursor.execute("""
                        SELECT COUNT(*) FROM cotizaciones 
                        WHERE id_empresa = %s AND estado = 'pendiente'
                    """, [empresa['id_empresa']])
                    cotizaciones_pendientes_count = cursor.fetchone()[0]
                    
                    cursor.execute("""
                        SELECT COUNT(*) FROM cotizaciones 
                        WHERE id_empresa = %s AND estado = 'aceptada'
                    """, [empresa['id_empresa']])
                    servicios_asignar_count = cursor.fetchone()[0]
                    
                    cursor.execute("""
                        SELECT COUNT(*) FROM operadores 
                        WHERE empresa = %s AND autorizado = 1
                    """, [empresa['id_empresa']])
                    operadores_disponibles_count = cursor.fetchone()[0]
                    
                    solicitudes_lista = []
                    cotizaciones_lista = []
                    servicios_lista = []
                    operadores_lista = []
                    
                    if filtro == 'disponibles':
                        cursor.execute("""
                            SELECT id_solicitud, origen, destino, tipo_servicio, 
                                   fecha_servicio, hora_servicio, num_pasajeros, estado, fecha_creacion
                            FROM solicitudes 
                            WHERE estado = 'pendiente'
                            ORDER BY fecha_creacion DESC
                        """)
                        for row in cursor.fetchall():
                            solicitudes_lista.append({
                                'id_solicitud': row[0],
                                'origen': row[1],
                                'destino': row[2],
                                'tipo_servicio': row[3],
                                'fecha_servicio': row[4],
                                'hora_servicio': row[5],
                                'num_pasajeros': row[6],
                                'estado': row[7],
                                'fecha_creacion': row[8],
                            })
                    
                    elif filtro == 'pendientes':
                        cursor.execute("""
                            SELECT c.id_cotizacion, c.monto, c.tiempo_estimado, c.observaciones,
                                   c.estado, c.fecha_creacion,
                                   s.id_solicitud, s.origen, s.destino, s.tipo_servicio, s.fecha_servicio
                            FROM cotizaciones c
                            JOIN solicitudes s ON c.id_solicitud = s.id_solicitud
                            WHERE c.id_empresa = %s AND c.estado = 'pendiente'
                            ORDER BY c.fecha_creacion DESC
                        """, [empresa['id_empresa']])
                        for row in cursor.fetchall():
                            cotizaciones_lista.append({
                                'id_cotizacion': row[0],
                                'monto': row[1],
                                'tiempo_estimado': row[2],
                                'observaciones': row[3],
                                'estado': row[4],
                                'fecha_creacion': row[5],
                                'solicitud': {
                                    'id_solicitud': row[6],
                                    'origen': row[7],
                                    'destino': row[8],
                                    'tipo_servicio': row[9],
                                    'fecha_servicio': row[10],
                                }
                            })
                    
                    elif filtro == 'asignar':
                        cursor.execute("""
                            SELECT c.id_cotizacion, c.monto, c.tiempo_estimado, c.observaciones,
                                   c.estado, c.fecha_actualizacion,
                                   s.id_solicitud, s.origen, s.destino, s.tipo_servicio, s.fecha_servicio
                            FROM cotizaciones c
                            JOIN solicitudes s ON c.id_solicitud = s.id_solicitud
                            WHERE c.id_empresa = %s AND c.estado = 'aceptada'
                            ORDER BY c.fecha_actualizacion DESC
                        """, [empresa['id_empresa']])
                        for row in cursor.fetchall():
                            servicios_lista.append({
                                'id_cotizacion': row[0],
                                'monto': row[1],
                                'tiempo_estimado': row[2],
                                'observaciones': row[3],
                                'estado': row[4],
                                'fecha_actualizacion': row[5],
                                'solicitud': {
                                    'id_solicitud': row[6],
                                    'origen': row[7],
                                    'destino': row[8],
                                    'tipo_servicio': row[9],
                                    'fecha_servicio': row[10],
                                }
                            })
                    
                    elif filtro == 'operadores':
                        cursor.execute("""
                            SELECT o.id_operador, o.tipo_vehiculo, o.placa, o.capacidad,
                                   u.nombre, u.email, u.telefono
                            FROM operadores o
                            JOIN usuarios u ON o.usuario = u.id_usuario
                            WHERE o.empresa = %s AND o.autorizado = 1
                            ORDER BY u.nombre
                        """, [empresa['id_empresa']])
                        for row in cursor.fetchall():
                            operadores_lista.append({
                                'id_operador': row[0],
                                'tipo_vehiculo': row[1],
                                'placa': row[2],
                                'capacidad': row[3],
                                'usuario': {
                                    'nombre': row[4],
                                    'email': row[5],
                                    'telefono': row[6],
                                }
                            })
                    
                    context.update({
                        'solicitudes_disponibles_count': solicitudes_disponibles_count,
                        'cotizaciones_pendientes_count': cotizaciones_pendientes_count,
                        'servicios_asignar_count': servicios_asignar_count,
                        'operadores_disponibles_count': operadores_disponibles_count,
                        'solicitudes_lista': solicitudes_lista,
                        'cotizaciones_lista': cotizaciones_lista,
                        'servicios_lista': servicios_lista,
                        'operadores_lista': operadores_lista,
                    })
                    print(f"[v0] Datos cargados exitosamente - Filtro: {filtro}")
                    print(f"[v0] Counts: Disponibles={solicitudes_disponibles_count}, Pendientes={cotizaciones_pendientes_count}, Asignar={servicios_asignar_count}, Operadores={operadores_disponibles_count}")
                    
            except Exception as e:
                print(f"[v0] Error al cargar datos de empresa validada: {e}")
                import traceback
                traceback.print_exc()
        
        print("[v0] Renderizando template empresa/dashboard.html")
        return render(request, 'empresa/dashboard.html', context)
        
    except Exception as e:
        print(f"[v0] Error general: {e}")
        import traceback
        traceback.print_exc()
        messages.error(request, f"Error al cargar el dashboard: {str(e)}")
        return redirect('usuarios:login')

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
