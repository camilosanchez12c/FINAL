from django.urls import path
from . import views

app_name = 'usuarios'

urlpatterns = [
    # Autenticación
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    
    # Registro
    path('registro/cliente/', views.registro_cliente, name='registro_cliente'),
    path('registro/empresa/', views.registro_empresa, name='registro_empresa'),
    path('registro/operador/', views.registro_operador, name='registro_operador'),
    
    # Recuperar contraseña
    path('recuperar/', views.recuperar_password, name='recuperar_password'),
    path('restablecer/<str:token>/', views.restablecer_password, name='restablecer_password'),
    
    # Dashboards por rol
    path('cliente/dashboard/', views.dashboard_cliente, name='dashboard_cliente'),
    path('empresa/dashboard/', views.dashboard_empresa, name='dashboard_empresa'),
    path('operador/dashboard/', views.dashboard_operador, name='dashboard_operador'),
    
    # Admin dashboard y gestión
    path('admin/dashboard/', views.dashboard_admin, name='dashboard_admin'),
    path('admin/empresas/', views.admin_empresas_pendientes, name='admin_empresas_pendientes'),
    path('admin/empresas/validadas/', views.admin_empresas_validadas, name='admin_empresas_validadas'),
    path('admin/operadores/autorizados/', views.admin_operadores_autorizados, name='admin_operadores_autorizados'),
    path('admin/operadores/', views.admin_operadores_pendientes, name='admin_operadores_pendientes'),
    path('admin/empresa/<int:empresa_id>/aprobar/', views.admin_aprobar_empresa, name='admin_aprobar_empresa'),
    path('admin/empresa/<int:empresa_id>/rechazar/', views.admin_rechazar_empresa, name='admin_rechazar_empresa'),
    path('admin/operador/<int:operador_id>/aprobar/', views.admin_aprobar_operador, name='admin_aprobar_operador'),
    path('admin/operador/<int:operador_id>/rechazar/', views.admin_rechazar_operador, name='admin_rechazar_operador'),
    path('admin/empresa/<int:empresa_id>/documentos/', views.admin_ver_documentos_empresa, name='admin_ver_documentos_empresa'),
    path('admin/operador/<int:operador_id>/documentos/', views.admin_ver_documentos_operador, name='admin_ver_documentos_operador'),
]
