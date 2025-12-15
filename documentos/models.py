from django.db import models
from usuarios.models import Usuario
from empresas.models import Empresa
from vehiculos.models import Vehiculo
from operadores.models import Operador

class TipoDocumento(models.Model):
    APLICA_CHOICES = [
        ('usuario', 'Usuario'),
        ('empresa', 'Empresa'),
        ('vehiculo', 'Vehículo'),
        ('operador', 'Operador'),
    ]

    id_tipo = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=100)
    aplica_a = models.CharField(max_length=20, choices=APLICA_CHOICES)
    obligatorio = models.BooleanField(default=False)
    descripcion = models.CharField(max_length=255, blank=True, null=True)

    class Meta:
        db_table = 'tipos_documento'
        managed = False

    def __str__(self):
        return f"{self.nombre} ({self.aplica_a})"


class Documento(models.Model):
    ESTADO_CHOICES = [
        ('pendiente', 'Pendiente'),
        ('aprobado', 'Aprobado'),
        ('rechazado', 'Rechazado'),
    ]

    id_documento = models.AutoField(primary_key=True)
    tipo_documento = models.ForeignKey(TipoDocumento, on_delete=models.PROTECT, db_column='tipo_documento_id')
    usuario = models.ForeignKey(Usuario, on_delete=models.CASCADE, null=True, blank=True,
                                 db_column='usuario_id', related_name='documentos')
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, null=True, blank=True,
                                 db_column='empresa_id', related_name='documentos')
    vehiculo = models.ForeignKey(Vehiculo, on_delete=models.CASCADE, null=True, blank=True,
                                  db_column='vehiculo_id', related_name='documentos')
    operador = models.ForeignKey(Operador, on_delete=models.CASCADE, null=True, blank=True,
                                  db_column='operador_id', related_name='documentos')
    nombre_archivo = models.CharField(max_length=255)
    ruta_archivo = models.CharField(max_length=500)
    tamaño_bytes = models.IntegerField(blank=True, null=True, db_column='tamaño_bytes')
    tipo_mime = models.CharField(max_length=100, blank=True, null=True)
    fecha_vencimiento = models.DateField(blank=True, null=True)
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='pendiente')
    motivo_rechazo = models.TextField(blank=True, null=True)
    validado_por = models.ForeignKey(Usuario, on_delete=models.SET_NULL, null=True, blank=True,
                                      db_column='validado_por', related_name='documentos_validados')
    fecha_validacion = models.DateTimeField(blank=True, null=True)
    fecha_subida = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'documentos'
        managed = False

    def __str__(self):
        return f"{self.tipo_documento.nombre} - {self.nombre_archivo}"