from django.db import models
from empresas.models import Empresa

class TipoVehiculo(models.Model):
    id_tipo = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=100)
    descripcion = models.CharField(max_length=255, blank=True, null=True)
    capacidad_min = models.IntegerField(blank=True, null=True)
    capacidad_max = models.IntegerField(blank=True, null=True)

    class Meta:
        db_table = 'tipos_vehiculo'
        managed = False

    def __str__(self):
        return self.nombre


class Vehiculo(models.Model):
    id_vehiculo = models.AutoField(primary_key=True)
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, db_column='empresa_id', related_name='vehiculos')
    placa = models.CharField(max_length=10, unique=True)
    tipo_vehiculo = models.ForeignKey(TipoVehiculo, on_delete=models.PROTECT, db_column='tipo_vehiculo_id')
    marca = models.CharField(max_length=50, blank=True, null=True)
    modelo = models.CharField(max_length=50, blank=True, null=True)
    año = models.IntegerField(blank=True, null=True, db_column='año')
    capacidad_pasajeros = models.IntegerField()
    color = models.CharField(max_length=30, blank=True, null=True)
    soat_vigente = models.BooleanField(default=False)
    fecha_vencimiento_soat = models.DateField(blank=True, null=True)
    tecnomecanica_vigente = models.BooleanField(default=False)
    fecha_vencimiento_tecnomecanica = models.DateField(blank=True, null=True)
    disponible = models.BooleanField(default=True)
    activo = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'vehiculos'
        managed = False

    def __str__(self):
        return f"{self.placa} - {self.marca} {self.modelo}"