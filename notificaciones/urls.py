from django.urls import path
from . import views

urlpatterns = [
    path('', views.mis_notificaciones, name='mis_notificaciones'),
    path('marcar-leida/<int:notificacion_id>/', views.marcar_leida, name='marcar_leida'),
    path('marcar-todas-leidas/', views.marcar_todas_leidas, name='marcar_todas_leidas'),
    path('api/no-leidas/', views.obtener_notificaciones_no_leidas, name='obtener_notificaciones_no_leidas'),
]
