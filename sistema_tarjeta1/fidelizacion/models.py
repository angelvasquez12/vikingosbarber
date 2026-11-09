import uuid
from django.db import models
from django.utils import timezone


class Cliente(models.Model):
    rut = models.CharField(max_length=12, unique=True)
    nombre = models.CharField(max_length=120)
    email = models.EmailField(max_length=150, unique=True)
    activo = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.nombre} ({self.rut})"


class Banco(models.Model):
    nombre = models.CharField(max_length=100)
    codigo = models.CharField(max_length=30, unique=True)

    def __str__(self):
        return self.nombre


class Tarjeta(models.Model):
    ESTADOS = [
        ("activa", "Activa"),
        ("bloqueada", "Bloqueada"),
        ("inactiva", "Inactiva"),
    ]

    cliente = models.ForeignKey(
        Cliente,
        on_delete=models.CASCADE,
        related_name="tarjetas"
    )
    numero_enmascarado = models.CharField(max_length=25)
    saldo = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    estado = models.CharField(max_length=20, choices=ESTADOS, default="activa")

    def __str__(self):
        return f"{self.numero_enmascarado} - {self.cliente.nombre}"


class InstrumentoFinanciero(models.Model):
    TIPOS = [
        ("tarjeta", "Tarjeta"),
        ("cuenta_vista", "Cuenta vista"),
        ("billetera", "Billetera digital"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    banco = models.ForeignKey(
        Banco,
        on_delete=models.PROTECT,
        related_name="instrumentos"
    )
    tarjeta = models.OneToOneField(
        Tarjeta,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="instrumento"
    )
    identificador_externo = models.CharField(max_length=150, null=True, blank=True)
    tipo = models.CharField(max_length=30, choices=TIPOS)
    es_interno = models.BooleanField(default=True)
    creado_en = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        if self.es_interno:
            return f"Interno: {self.tarjeta}"
        return f"{self.banco.nombre}: {self.identificador_externo}"


class Movimiento(models.Model):
    ESTADOS = [
        ("pendiente", "Pendiente"),
        ("completado", "Completado"),
        ("rechazado", "Rechazado"),
    ]

    origen = models.ForeignKey(
        InstrumentoFinanciero,
        on_delete=models.PROTECT,
        related_name="movimientos_enviados"
    )
    destino = models.ForeignKey(
        InstrumentoFinanciero,
        on_delete=models.PROTECT,
        related_name="movimientos_recibidos"
    )
    monto = models.DecimalField(max_digits=15, decimal_places=2)
    fecha = models.DateTimeField(default=timezone.now)
    estado = models.CharField(max_length=20, choices=ESTADOS, default="pendiente")
    referencia_operacion = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return f"{self.referencia_operacion} - ${self.monto}"
    
# python3 manage.py makemigrations
# python3 manage.py migrate
#uuid