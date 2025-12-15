from django.db import models
from solicitudes.models import Solicitud
from empresas.models import Empresa
from operadores.models import Operador
from vehiculos.models import Vehiculo

class Operacion(models.Model):
    ESTADOS = [
        ('asignada', 'Operador Asignado'),
        ('en_ruta_origen', 'En Ruta al Origen'),
        ('en_carga', 'Cargando Mercancía'),
        ('en_ruta_destino', 'En Ruta al Destino'),
        ('en_descarga', 'Descargando Mercancía'),
        ('completada', 'Completada'),
        ('cancelada', 'Cancelada')
    ]
    
    id_operacion = models.AutoField(primary_key=True)
    solicitud = models.OneToOneField(Solicitud, on_delete=models.CASCADE, db_column='id_solicitud')
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, null=True, db_column='id_empresa')
    operador = models.ForeignKey(Operador, on_delete=models.CASCADE, null=True, db_column='id_operador')
    vehiculo = models.ForeignKey(Vehiculo, on_delete=models.CASCADE, null=True, db_column='id_vehiculo')
    estado = models.CharField(max_length=20, choices=ESTADOS, default='asignada')
    fecha_asignacion = models.DateTimeField(auto_now_add=True)
    fecha_inicio = models.DateTimeField(null=True, blank=True)
    fecha_finalizacion = models.DateTimeField(null=True, blank=True)
    observaciones = models.TextField(null=True, blank=True)
    calificacion_cliente = models.IntegerField(null=True, blank=True)
    comentario_cliente = models.TextField(null=True, blank=True)
    
    class Meta:
        db_table = 'operaciones'
        
    def __str__(self):
        return f"Operación #{self.id_operacion} - Solicitud #{self.solicitud.id_solicitud}"
