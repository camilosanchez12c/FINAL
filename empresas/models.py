from django.db import models
from usuarios.models import Usuario

class Region(models.Model):
    id_region = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=100)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'regiones'

    def __str__(self):
        return self.nombre


class Empresa(models.Model):
    ESTADOS = [
        ('pendiente', 'Pendiente'),
        ('validada', 'Validada'),
        ('rechazada', 'Rechazada'),
    ]

    id_empresa = models.AutoField(primary_key=True)
    usuario = models.OneToOneField(Usuario, on_delete=models.CASCADE, related_name='empresa', db_column='usuario')
    nit = models.CharField(max_length=20, unique=True)
    razon_social = models.CharField(max_length=200)
    nombre_comercial = models.CharField(max_length=200, blank=True, null=True)
    direccion = models.CharField(max_length=255)
    ciudad = models.CharField(max_length=100)
    region = models.ForeignKey(Region, on_delete=models.SET_NULL, null=True, blank=True, db_column='region')
    representante_legal = models.CharField(max_length=100)
    telefono_empresa = models.CharField(max_length=20)
    email_empresa = models.EmailField()
    estado = models.CharField(max_length=20, choices=ESTADOS, default='pendiente')
    
    doc_camara_comercio = models.FileField(upload_to='empresas/documentos/', blank=True, null=True)
    doc_camara_comercio_vencimiento = models.DateField(blank=True, null=True)
    doc_rut = models.FileField(upload_to='empresas/documentos/', blank=True, null=True)
    doc_certificado_habilitacion = models.FileField(upload_to='empresas/documentos/', blank=True, null=True)
    doc_certificado_habilitacion_vencimiento = models.DateField(blank=True, null=True)
    doc_polizas = models.FileField(upload_to='empresas/documentos/', blank=True, null=True)
    doc_polizas_vencimiento = models.DateField(blank=True, null=True)
    doc_plan_seguridad_vial = models.FileField(upload_to='empresas/documentos/', blank=True, null=True)
    doc_plan_seguridad_vial_vencimiento = models.DateField(blank=True, null=True)
    
    validado_por = models.ForeignKey(Usuario, on_delete=models.SET_NULL, null=True, blank=True, related_name='empresas_validadas', db_column='validado_por')
    fecha_validacion = models.DateTimeField(null=True, blank=True)
    motivo_rechazo = models.TextField(blank=True, null=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'empresas'

    def __str__(self):
        return self.razon_social
