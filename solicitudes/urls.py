from django.urls import path
from . import views

app_name = 'solicitudes'

urlpatterns = [
    path('crear/', views.crear_solicitud, name='crear_solicitud'),
    path('mis-solicitudes/', views.mis_solicitudes, name='mis_solicitudes'),
    path('detalle/<int:solicitud_id>/', views.detalle_solicitud, name='detalle_solicitud'),
    path('cancelar/<int:solicitud_id>/', views.cancelar_solicitud, name='cancelar_solicitud'),
    path('aceptar-cotizacion/<int:cotizacion_id>/', views.aceptar_cotizacion, name='aceptar_cotizacion'),
]
