from django.db import models
from usuarios.models import Usuario

class Notificacion(models.Model):
    TIPOS = [
        ('solicitud_creada', 'Solicitud Creada'),
        ('cotizacion_recibida', 'Cotización Recibida'),
        ('cotizacion_aceptada', 'Cotización Aceptada'),
        ('operador_asignado', 'Operador Asignado'),
        ('estado_actualizado', 'Estado Actualizado'),
        ('servicio_completado', 'Servicio Completado'),
    ]
    
    id_notificacion = models.AutoField(primary_key=True)
    usuario = models.ForeignKey(Usuario, on_delete=models.CASCADE, db_column='id_usuario')
    tipo = models.CharField(max_length=50, choices=TIPOS)
    titulo = models.CharField(max_length=200)
    mensaje = models.TextField()
    url = models.CharField(max_length=255, null=True, blank=True)
    leida = models.BooleanField(default=False)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'notificaciones'
        ordering = ['-fecha_creacion']
        
    def __str__(self):
        return f"{self.titulo} - {self.usuario.nombre}"
