from django.db import models
from usuarios.models import Usuario
from solicitudes.models import Solicitud
from operaciones.models import Oferta

class OperationLog(models.Model):
    id_log = models.AutoField(primary_key=True)
    usuario = models.ForeignKey(Usuario, on_delete=models.SET_NULL, null=True, blank=True, db_column='usuario_id')
    accion = models.CharField(max_length=100)
    tabla_afectada = models.CharField(max_length=50, blank=True, null=True)
    registro_id = models.IntegerField(blank=True, null=True)
    datos_anteriores = models.JSONField(blank=True, null=True)
    datos_nuevos = models.JSONField(blank=True, null=True)
    ip_address = models.CharField(max_length=45, blank=True, null=True)
    user_agent = models.CharField(max_length=255, blank=True, null=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'operation_logs'
        managed = False

    def __str__(self):
        return f"{self.accion} - {self.fecha_creacion}"


class Mensaje(models.Model):
    id_mensaje = models.AutoField(primary_key=True)
    solicitud = models.ForeignKey(Solicitud, on_delete=models.CASCADE, null=True, blank=True,
                                   db_column='solicitud_id', related_name='mensajes')
    oferta = models.ForeignKey(Oferta, on_delete=models.CASCADE, null=True, blank=True,
                                db_column='oferta_id', related_name='mensajes')
    emisor = models.ForeignKey(Usuario, on_delete=models.PROTECT, db_column='emisor_id', related_name='mensajes_enviados')
    receptor = models.ForeignKey(Usuario, on_delete=models.PROTECT, db_column='receptor_id', related_name='mensajes_recibidos')
    mensaje = models.TextField()
    leido = models.BooleanField(default=False)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_lectura = models.DateTimeField(blank=True, null=True)

    class Meta:
        db_table = 'mensajes'
        managed = False

    def __str__(self):
        return f"Mensaje de {self.emisor.nombre} a {self.receptor.nombre}"