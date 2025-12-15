from django.db import models
from usuarios.models import Usuario
from empresas.models import Empresa
from vehiculos.models import Vehiculo
from operadores.models import Operador
from solicitudes.models import Solicitud

class Oferta(models.Model):
    ESTADO_CHOICES = [
        ('pendiente', 'Pendiente'),
        ('aceptada', 'Aceptada'),
        ('rechazada', 'Rechazada'),
        ('expirada', 'Expirada'),
    ]

    id_oferta = models.AutoField(primary_key=True)
    solicitud = models.ForeignKey(Solicitud, on_delete=models.CASCADE, db_column='solicitud_id', related_name='ofertas')
    empresa = models.ForeignKey(Empresa, on_delete=models.CASCADE, null=True, blank=True,
                                 db_column='empresa_id', related_name='ofertas')
    operador = models.ForeignKey(Operador, on_delete=models.CASCADE, null=True, blank=True,
                                  db_column='operador_id', related_name='ofertas')
    vehiculo_propuesto = models.ForeignKey(Vehiculo, on_delete=models.PROTECT, db_column='vehiculo_propuesto_id')
    precio = models.DecimalField(max_digits=12, decimal_places=2)
    mensaje = models.TextField(blank=True, null=True)
    condiciones = models.TextField(blank=True, null=True)
    tiempo_validez_horas = models.IntegerField(default=24)
    fecha_expiracion = models.DateTimeField(blank=True, null=True)
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='pendiente')
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'ofertas'
        managed = False

    def __str__(self):
        return f"Oferta #{self.id_oferta} - ${self.precio}"


class Contrato(models.Model):
    ESTADO_CHOICES = [
        ('activo', 'Activo'),
        ('en_ejecucion', 'En Ejecución'),
        ('finalizado', 'Finalizado'),
        ('cancelado', 'Cancelado'),
    ]

    id_contrato = models.AutoField(primary_key=True)
    numero_contrato = models.CharField(max_length=50, unique=True, blank=True, null=True)
    solicitud = models.ForeignKey(Solicitud, on_delete=models.PROTECT, db_column='solicitud_id')
    oferta = models.ForeignKey(Oferta, on_delete=models.PROTECT, db_column='oferta_id')
    cliente = models.ForeignKey(Usuario, on_delete=models.PROTECT, db_column='cliente_id', related_name='contratos_cliente')
    empresa = models.ForeignKey(Empresa, on_delete=models.SET_NULL, null=True, blank=True,
                                 db_column='empresa_id', related_name='contratos')
    operador = models.ForeignKey(Operador, on_delete=models.SET_NULL, null=True, blank=True,
                                  db_column='operador_id', related_name='contratos')
    vehiculo = models.ForeignKey(Vehiculo, on_delete=models.PROTECT, db_column='vehiculo_id')
    precio_acordado = models.DecimalField(max_digits=12, decimal_places=2)
    condiciones = models.TextField(blank=True, null=True)
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='activo')
    fecha_inicio = models.DateField(blank=True, null=True)
    fecha_fin = models.DateField(blank=True, null=True)
    observaciones = models.TextField(blank=True, null=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'contratos'
        managed = False

    def __str__(self):
        return f"Contrato {self.numero_contrato}"


class Asignacion(models.Model):
    ESTADO_CHOICES = [
        ('asignado', 'Asignado'),
        ('en_camino', 'En Camino'),
        ('en_servicio', 'En Servicio'),
        ('finalizado', 'Finalizado'),
        ('cancelado', 'Cancelado'),
    ]

    id_asignacion = models.AutoField(primary_key=True)
    contrato = models.ForeignKey(Contrato, on_delete=models.CASCADE, db_column='contrato_id', related_name='asignaciones')
    operador = models.ForeignKey(Operador, on_delete=models.PROTECT, db_column='operador_id')
    vehiculo = models.ForeignKey(Vehiculo, on_delete=models.PROTECT, db_column='vehiculo_id')
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='asignado')
    fecha_asignacion = models.DateTimeField(auto_now_add=True)
    fecha_inicio_servicio = models.DateTimeField(blank=True, null=True)
    fecha_fin_servicio = models.DateTimeField(blank=True, null=True)
    observaciones = models.TextField(blank=True, null=True)

    class Meta:
        db_table = 'asignaciones'
        managed = False

    def __str__(self):
        return f"Asignacion #{self.id_asignacion}"


class Checkpoint(models.Model):
    TIPO_CHOICES = [
        ('inicio', 'Inicio'),
        ('parada', 'Parada'),
        ('incidencia', 'Incidencia'),
        ('fin', 'Fin'),
    ]

    id_checkpoint = models.AutoField(primary_key=True)
    asignacion = models.ForeignKey(Asignacion, on_delete=models.CASCADE, db_column='asignacion_id', related_name='checkpoints')
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES)
    ubicacion = models.CharField(max_length=255, blank=True, null=True)
    latitud = models.DecimalField(max_digits=10, decimal_places=8, blank=True, null=True)
    longitud = models.DecimalField(max_digits=11, decimal_places=8, blank=True, null=True)
    descripcion = models.TextField(blank=True, null=True)
    fecha_registro = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'checkpoints'
        managed = False

    def __str__(self):
        return f"Checkpoint {self.tipo}"


class Pago(models.Model):
    METODO_CHOICES = [
        ('efectivo', 'Efectivo'),
        ('transferencia', 'Transferencia'),
        ('tarjeta', 'Tarjeta'),
        ('pasarela', 'Pasarela de Pago'),
    ]
    ESTADO_CHOICES = [
        ('pendiente', 'Pendiente'),
        ('completado', 'Completado'),
        ('fallido', 'Fallido'),
        ('reembolsado', 'Reembolsado'),
    ]

    id_pago = models.AutoField(primary_key=True)
    contrato = models.ForeignKey(Contrato, on_delete=models.CASCADE, db_column='contrato_id', related_name='pagos')
    monto = models.DecimalField(max_digits=12, decimal_places=2)
    metodo_pago = models.CharField(max_length=20, choices=METODO_CHOICES)
    referencia_pago = models.CharField(max_length=100, blank=True, null=True)
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='pendiente')
    comprobante_url = models.CharField(max_length=500, blank=True, null=True)
    fecha_pago = models.DateTimeField(blank=True, null=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'pagos'
        managed = False

    def __str__(self):
        return f"Pago #{self.id_pago} - ${self.monto}"