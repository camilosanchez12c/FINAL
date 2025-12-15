from django.urls import path
from . import views

urlpatterns = [
    path('dashboard/', views.dashboard_operador, name='dashboard_operador'),
    path('detalle-operacion/<int:operacion_id>/', views.detalle_operacion_operador, name='detalle_operacion_operador'),
    path('actualizar-estado/<int:operacion_id>/', views.actualizar_estado_operacion, name='actualizar_estado_operacion'),
]
