from django.urls import path
from . import views

urlpatterns = [
    path('dashboard/', views.dashboard_empresa, name='dashboard_empresa'),
    path('enviar-cotizacion/<int:solicitud_id>/', views.enviar_cotizacion, name='enviar_cotizacion'),
    path('detalle-solicitud/<int:solicitud_id>/', views.detalle_solicitud_empresa, name='detalle_solicitud_empresa'),
    path('asignar-operador/<int:solicitud_id>/', views.asignar_operador, name='asignar_operador'),
    path('servicios-activos/', views.servicios_activos_empresa, name='servicios_activos_empresa'),
    path('detalle-operacion/<int:operacion_id>/', views.detalle_operacion_empresa, name='detalle_operacion_empresa'),
]
