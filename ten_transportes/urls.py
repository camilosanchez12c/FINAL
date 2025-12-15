from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('', include('core.urls')),
    path('usuarios/', include('usuarios.urls')),
    path('solicitudes/', include('solicitudes.urls')),
    path('empresa/', include('empresas.urls')),
    path('operador/', include('operadores.urls')),
    path('notificaciones/', include('notificaciones.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
