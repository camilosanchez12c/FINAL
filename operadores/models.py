from django.db import models
from usuarios.models import Usuario
from empresas.models import Empresa

class CategoriaLicencia(models.Model):
    id_categoria = models.AutoField(primary_key=True)
    codigo = models.CharField(max_length=10, unique=True)
    descripcion = models.CharField(max_length=255, blank=True, null=True)

    class Meta:
        db_table = 'categorias_licencia'

    def __str__(self):
        return f"{self.codigo} - {self.descripcion}"


class Operador(models.Model):
    id_operador = models.AutoField(primary_key=True)
    usuario = models.OneToOneField(Usuario, on_delete=models.CASCADE, related_name='operador', db_column='usuario')
    empresa = models.ForeignKey(Empresa, on_delete=models.SET_NULL, null=True, blank=True, db_column='empresa')
    licencia = models.CharField(max_length=50)
    categoria_licencia = models.ForeignKey(CategoriaLicencia, on_delete=models.PROTECT, db_column='categoria_licencia')
    fecha_vencimiento_licencia = models.DateField(blank=True, null=True)
    autorizado = models.BooleanField(default=False)
    autorizado_por = models.ForeignKey(Usuario, on_delete=models.SET_NULL, null=True, blank=True, related_name='operadores_autorizados', db_column='autorizado_por')
    fecha_autorizacion = models.DateTimeField(blank=True, null=True)
    motivo_rechazo = models.TextField(blank=True, null=True)
    
    placa_vehiculo = models.CharField(max_length=10, blank=True, null=True)
    vehiculo_foto_frontal = models.CharField(max_length=255, blank=True, null=True)
    vehiculo_foto_trasera = models.CharField(max_length=255, blank=True, null=True)
    vehiculo_foto_lateral_izq = models.CharField(max_length=255, blank=True, null=True)
    vehiculo_foto_lateral_der = models.CharField(max_length=255, blank=True, null=True)
    
    doc_soat = models.CharField(max_length=255, blank=True, null=True)
    doc_soat_vencimiento = models.DateField(blank=True, null=True)
    doc_tecnomecanica = models.CharField(max_length=255, blank=True, null=True)
    doc_tecnomecanica_vencimiento = models.DateField(blank=True, null=True)
    doc_polizas = models.CharField(max_length=255, blank=True, null=True)
    doc_polizas_vencimiento = models.DateField(blank=True, null=True)
    doc_arl = models.CharField(max_length=255, blank=True, null=True)
    doc_arl_vencimiento = models.DateField(blank=True, null=True)
    
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'operadores'

    def __str__(self):
        return f"{self.usuario.nombre} - {self.licencia}"
