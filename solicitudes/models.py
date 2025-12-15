from django.db import models
from usuarios.models import Usuario
from vehiculos.models import TipoVehiculo

class Solicitud(models.Model):
    ESTADOS = [
        ('pendiente', 'Pendiente'),
        ('cotizada', 'Cotizada'),
        ('aceptada', 'Aceptada'),
        ('rechazada', 'Rechazada'),
        ('cancelada', 'Cancelada'),
        ('completada', 'Completada')
    ]
    
    TIPOS_SERVICIO = [
        ('urbano', 'Urbano'),
        ('intermunicipal', 'Intermunicipal'),
        ('especial', 'Especial')
    ]
    
    id_solicitud = models.AutoField(primary_key=True)
    cliente = models.ForeignKey(Usuario, on_delete=models.CASCADE, db_column='cliente')
    tipo_servicio = models.CharField(max_length=20, choices=TIPOS_SERVICIO)
    origen = models.CharField(max_length=255)
    destino = models.CharField(max_length=255)
    fecha_servicio = models.DateField()
    hora_servicio = models.TimeField()
    num_pasajeros = models.IntegerField()
    tipo_vehiculo = models.ForeignKey(TipoVehiculo, on_delete=models.SET_NULL, null=True, blank=True, db_column='tipo_vehiculo')
    observaciones = models.TextField(null=True, blank=True)
    estado = models.CharField(max_length=20, choices=ESTADOS, default='pendiente')
    fecha_creacion = models.DateTimeField(auto_now_add=True, db_column='fecha_creacion')
    fecha_actualizacion = models.DateTimeField(auto_now=True, db_column='fecha_actualizacion')
    
    class Meta:
        db_table = 'solicitudes'
        
    def __str__(self):
        return f"Solicitud #{self.id_solicitud} - {self.cliente.nombre}"

class Cotizacion(models.Model):
    ESTADOS = [
        ('pendiente', 'Pendiente'),
        ('aceptada', 'Aceptada'),
        ('rechazada', 'Rechazada')
    ]
    
    id_cotizacion = models.AutoField(primary_key=True)
    solicitud = models.ForeignKey(Solicitud, on_delete=models.CASCADE, related_name='cotizaciones', db_column='id_solicitud')
    empresa = models.ForeignKey('empresas.Empresa', on_delete=models.CASCADE, db_column='id_empresa')
    monto = models.DecimalField(max_digits=10, decimal_places=2)
    observaciones = models.TextField(null=True, blank=True)
    tiempo_estimado = models.CharField(max_length=100, null=True, blank=True)
    estado = models.CharField(max_length=20, choices=ESTADOS, default='pendiente')
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'cotizaciones'
        
    def __str__(self):
        return f"Cotización #{self.id_cotizacion} - ${self.monto}"
