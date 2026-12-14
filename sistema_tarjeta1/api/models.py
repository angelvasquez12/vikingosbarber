from django.contrib.auth.models import User
from django.db import models

from fidelizacion.models import Banco, Tarjeta



class SistemaExterno(models.Model):
    TIPOS = [
        ("bodega", "Bodega"),
        ("sucursal", "Sucursal"),
        ("transporte", "Transporte"),
        ("tarjeta", "Otra Tarjeta"),
    ]

    usuario = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="sistema_externo"
    )
    nombre = models.CharField(max_length=100)
    tipo = models.CharField(max_length=20, choices=TIPOS)
    tarjeta = models.OneToOneField(
        Tarjeta,
        on_delete=models.PROTECT,
        related_name="sistema_externo"
    )
    banco = models.OneToOneField(
        Banco,
        on_delete=models.PROTECT,
        related_name="sistema_externo"
    )

    def __str__(self):
        return f"{self.nombre} ({self.get_tipo_display()})"
