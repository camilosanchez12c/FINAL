from django.db import models
from usuarios.models import Usuario
from empresas.models import Region
from vehiculos.models import TipoVehiculo

class Solicitud(models.Model):
    ESTADO_CHOICES = [
        ('pendiente', 'Pendiente'),
        ('con_ofertas', 'Con Ofertas'),
        ('confirmada', 'Confirmada'),
        ('en_curso', 'En Curso'),
        ('finalizada', 'Finalizada'),
        ('cancelada', 'Cancelada'),
    ]

    id_solicitud = models.AutoField(primary_key=True)
    cliente = models.ForeignKey(Usuario, on_delete=models.CASCADE, db_column='cliente_id', related_name='solicitudes')
    origen = models.CharField(max_length=255)
    origen_lat = models.DecimalField(max_digits=10, decimal_places=8, blank=True, null=True)
    origen_lng = models.DecimalField(max_digits=11, decimal_places=8, blank=True, null=True)
    destino = models.CharField(max_length=255)
    destino_lat = models.DecimalField(max_digits=10, decimal_places=8, blank=True, null=True)
    destino_lng = models.DecimalField(max_digits=11, decimal_places=8, blank=True, null=True)
    fecha_servicio = models.DateField()
    hora_servicio = models.TimeField()
    fecha_retorno = models.DateField(blank=True, null=True)
    hora_retorno = models.TimeField(blank=True, null=True)
    num_pasajeros = models.IntegerField()
    tipo_vehiculo_requerido = models.ForeignKey(TipoVehiculo, on_delete=models.SET_NULL, null=True, blank=True,
                                                 db_column='tipo_vehiculo_requerido')
    descripcion = models.TextField(blank=True, null=True)
    region = models.ForeignKey(Region, on_delete=models.SET_NULL, null=True, blank=True, db_column='region_id')
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='pendiente')
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'solicitudes'
        managed = False

    def __str__(self):
        return f"Solicitud #{self.id_solicitud} - {self.origen} a {self.destino}"