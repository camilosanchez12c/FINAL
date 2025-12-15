from django.db import models

class TipoVehiculo(models.Model):
    id_tipo = models.AutoField(primary_key=True, db_column='id_tipo')
    nombre = models.CharField(max_length=50, unique=True)
    capacidad_pasajeros = models.IntegerField(null=True, blank=True)
    descripcion = models.TextField(blank=True, null=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'tipos_vehiculo'

    def __str__(self):
        return self.nombre

class Vehiculo(models.Model):
    id_vehiculo = models.AutoField(primary_key=True, db_column='id_vehiculo')
    placa = models.CharField(max_length=10, unique=True)
    tipo_vehiculo = models.ForeignKey(TipoVehiculo, on_delete=models.CASCADE, db_column='tipo_vehiculo')
    empresa = models.ForeignKey('empresas.Empresa', on_delete=models.CASCADE, db_column='empresa')
    marca = models.CharField(max_length=50, blank=True, null=True)
    modelo = models.CharField(max_length=50, blank=True, null=True)
    anio = models.IntegerField(blank=True, null=True, db_column='anio')
    color = models.CharField(max_length=30, blank=True, null=True)
    capacidad = models.IntegerField(blank=True, null=True)
    
    soat = models.CharField(max_length=255, blank=True, null=True)
    fecha_vencimiento_soat = models.DateField(blank=True, null=True)
    tecnomecanica = models.CharField(max_length=255, blank=True, null=True)
    fecha_vencimiento_tecnomecanica = models.DateField(blank=True, null=True)
    tarjeta_operacion = models.CharField(max_length=255, blank=True, null=True)
    fecha_vencimiento_tarjeta_operacion = models.DateField(blank=True, null=True)
    poliza = models.CharField(max_length=255, blank=True, null=True)
    fecha_vencimiento_poliza = models.DateField(blank=True, null=True)
    
    operador_asignado = models.ForeignKey('usuarios.Usuario', on_delete=models.SET_NULL, blank=True, null=True, db_column='operador_asignado', related_name='vehiculos_asignados')
    estado = models.CharField(
        max_length=20, 
        default='disponible',
        choices=[
            ('disponible', 'Disponible'),
            ('en_servicio', 'En Servicio'),
            ('mantenimiento', 'Mantenimiento'),
            ('inactivo', 'Inactivo')
        ]
    )
    
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'vehiculos'
    
    def __str__(self):
        return f"{self.placa} - {self.marca} {self.modelo}"
