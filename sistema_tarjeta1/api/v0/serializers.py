"""
Serializers de la API interna /api/v0/.

Un serializer hace dos trabajos:
1. Convierte un objeto del modelo en JSON para responder.
2. Recibe el JSON que llega, lo valida y lo guarda en la base de datos.
"""
import uuid

from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from fidelizacion.models import Banco, Cliente, InstrumentoFinanciero, Movimiento, Tarjeta


def calcular_dv(numero):
    """Dígito verificador de un RUT chileno (módulo 11)."""
    suma = 0
    multiplicador = 2
    for digito in reversed(str(numero)):
        suma += int(digito) * multiplicador
        multiplicador = 2 if multiplicador == 7 else multiplicador + 1
    resto = 11 - (suma % 11)
    if resto == 11:
        return "0"
    if resto == 10:
        return "K"
    return str(resto)


# =============================================================================
# CLIENTE
# =============================================================================
class ClienteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Cliente
        fields = ["id", "rut", "nombre", "email", "activo"]
        read_only_fields = ["id"]

    def to_internal_value(self, data):
        """Antes de validar, deja el RUT y el email en un formato único:
        '12.345.678-k' -> '12345678-K' y 'Ana@Mail.CL' -> 'ana@mail.cl'.
        Así la revisión de 'no repetido' compara siempre el mismo formato."""
        data = data.copy()
        if isinstance(data.get("rut"), str):
            data["rut"] = data["rut"].replace(".", "").replace(" ", "").upper()
        if isinstance(data.get("email"), str):
            data["email"] = data["email"].strip().lower()
        return super().to_internal_value(data)

    def validate_rut(self, rut):
        """Revisa el formato y que el dígito verificador sea correcto."""
        if "-" not in rut:
            raise serializers.ValidationError("El RUT debe llevar guion. Ejemplo: 12345678-9")

        numero, dv = rut.split("-", 1)
        if not numero.isdigit() or len(dv) != 1:
            raise serializers.ValidationError("Formato de RUT no válido. Ejemplo: 12345678-9")

        if calcular_dv(numero) != dv:
            raise serializers.ValidationError("El dígito verificador del RUT no es correcto.")

        return f"{int(numero)}-{dv}"

    def validate_nombre(self, valor):
        nombre = valor.strip()
        if len(nombre) < 3:
            raise serializers.ValidationError("El nombre debe tener al menos 3 caracteres.")
        return nombre


# =============================================================================
# BANCO
# =============================================================================
class BancoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Banco
        fields = ["id", "nombre", "codigo"]
        read_only_fields = ["id"]

    def to_internal_value(self, data):
        """El código se guarda siempre en mayúsculas: 'mach' -> 'MACH'."""
        data = data.copy()
        if isinstance(data.get("codigo"), str):
            data["codigo"] = data["codigo"].strip().upper()
        return super().to_internal_value(data)


# =============================================================================
# TARJETA
# =============================================================================
class TarjetaSerializer(serializers.ModelSerializer):
    # Al leer, también se muestra el nombre del cliente (solo lectura)
    cliente_nombre = serializers.CharField(source="cliente.nombre", read_only=True)
    # Número de cuenta = id (UUID) de su instrumento interno.
    # Es el dato que se comparte con otros sistemas para recibir transferencias.
    numero_cuenta = serializers.CharField(source="instrumento.id", read_only=True)

    class Meta:
        model = Tarjeta
        fields = ["id", "cliente", "cliente_nombre", "numero_enmascarado", "numero_cuenta", "saldo", "estado"]
        read_only_fields = ["id"]

    def validate_saldo(self, saldo):
        if saldo < 0:
            raise serializers.ValidationError("El saldo no puede ser negativo.")
        return saldo

    def create(self, datos):
        """Al crear una tarjeta se crea también su instrumento financiero interno.
        transaction.atomic: se guardan los dos o ninguno."""
        with transaction.atomic():
            tarjeta = Tarjeta.objects.create(**datos)
            banco_interno, _ = Banco.objects.get_or_create(
                codigo="INTERNO",
                defaults={"nombre": "Sistema Tarjetas"},
            )
            InstrumentoFinanciero.objects.create(
                banco=banco_interno,
                tarjeta=tarjeta,
                tipo="tarjeta",
                es_interno=True,
            )
        return tarjeta


# =============================================================================
# INSTRUMENTO FINANCIERO
# Los internos se crean solos con cada tarjeta; por la API se crean los externos.
# =============================================================================
class InstrumentoFinancieroSerializer(serializers.ModelSerializer):
    banco_nombre = serializers.CharField(source="banco.nombre", read_only=True)

    class Meta:
        model = InstrumentoFinanciero
        fields = [
            "id", "banco", "banco_nombre", "tarjeta",
            "identificador_externo", "tipo", "es_interno", "creado_en",
        ]
        read_only_fields = ["id", "tarjeta", "es_interno", "creado_en"]

    def validate_banco(self, banco):
        if banco.codigo == "INTERNO":
            raise serializers.ValidationError("Los instrumentos del banco interno se crean junto con una tarjeta.")
        return banco

    def validate_tipo(self, tipo):
        if tipo == "tarjeta":
            raise serializers.ValidationError("Un instrumento externo debe ser cuenta_vista o billetera.")
        return tipo

    def validate_identificador_externo(self, valor):
        if not valor or not valor.strip():
            raise serializers.ValidationError("El identificador externo es obligatorio.")
        return valor.strip()

    def create(self, datos):
        return InstrumentoFinanciero.objects.create(es_interno=False, **datos)


# =============================================================================
# MOVIMIENTO
# =============================================================================
class MovimientoSerializer(serializers.ModelSerializer):
    origen_banco = serializers.CharField(source="origen.banco.nombre", read_only=True)
    destino_banco = serializers.CharField(source="destino.banco.nombre", read_only=True)
    # Número de la cuenta destino cuando es de otro banco o sistema
    destino_identificador = serializers.CharField(source="destino.identificador_externo", read_only=True)

    class Meta:
        model = Movimiento
        fields = [
            "id", "origen", "origen_banco", "destino", "destino_banco", "destino_identificador",
            "monto", "fecha", "estado", "referencia_operacion",
        ]
        read_only_fields = ["id", "fecha", "referencia_operacion"]

    def validate_monto(self, monto):
        if monto <= 0:
            raise serializers.ValidationError("El monto debe ser mayor que cero.")
        return monto

    def validate(self, datos):
        origen = datos.get("origen")
        destino = datos.get("destino")
        if origen and destino:
            if origen == destino:
                raise serializers.ValidationError("El origen y el destino no pueden ser el mismo.")
            if not origen.es_interno and not destino.es_interno:
                raise serializers.ValidationError("Al menos uno de los dos debe ser una tarjeta interna del sistema.")
        return datos

    def create(self, datos):
        """La fecha y la referencia las pone el sistema, no el usuario."""
        return Movimiento.objects.create(
            fecha=timezone.now(),
            referencia_operacion="OP-" + uuid.uuid4().hex[:16].upper(),
            **datos,
        )


class MovimientoEstadoSerializer(serializers.ModelSerializer):
    """Un movimiento financiero no se reescribe: al modificarlo solo cambia su estado."""

    class Meta:
        model = Movimiento
        fields = ["estado"]


# =============================================================================
# COMPRA EN MICRO-STORE (integración con el sistema del profesor)
# No son ModelSerializer: solo validan el JSON que manda React.
# =============================================================================
class ItemCompraSerializer(serializers.Serializer):
    product_id = serializers.IntegerField(min_value=1)
    quantity = serializers.IntegerField(min_value=1, max_value=1000)


class CompraSerializer(serializers.Serializer):
    tarjeta = serializers.PrimaryKeyRelatedField(queryset=Tarjeta.objects.select_related("instrumento"))
    items = ItemCompraSerializer(many=True)

    def validate_items(self, items):
        if not items:
            raise serializers.ValidationError("Agrega al menos un producto.")
        return items

    def validate_tarjeta(self, tarjeta):
        if not hasattr(tarjeta, "instrumento"):
            raise serializers.ValidationError("La tarjeta no tiene una cuenta interna asociada.")
        if tarjeta.estado != "activa":
            raise serializers.ValidationError("La tarjeta no está activa.")
        return tarjeta
