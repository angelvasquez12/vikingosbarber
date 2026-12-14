"""
Serializers de la API de integración /api/v1/.
Solo validan el JSON que envían los otros sistemas (no se guardan solos).
"""
from rest_framework import serializers


class TransferenciaSerializer(serializers.Serializer):
    """POST /api/v1/transferencias/  -> pagar desde la cuenta propia a otra cuenta de mi sistema."""
    cuenta_destino = serializers.CharField(max_length=150)
    monto = serializers.DecimalField(max_digits=15, decimal_places=2)
    descripcion = serializers.CharField(max_length=200, required=False, allow_blank=True)

    def validate_monto(self, monto):
        if monto <= 0:
            raise serializers.ValidationError("El monto debe ser mayor que cero.")
        return monto


class TransferenciaEntranteSerializer(serializers.Serializer):
    """POST /api/v1/transferencias/entrantes/  -> otro sistema de Tarjeta me envía dinero."""
    cuenta_destino = serializers.CharField(max_length=150)
    monto = serializers.DecimalField(max_digits=15, decimal_places=2)
    referencia = serializers.CharField(max_length=100)
    cuenta_origen = serializers.CharField(max_length=150, required=False, allow_blank=True)

    def validate_monto(self, monto):
        if monto <= 0:
            raise serializers.ValidationError("El monto debe ser mayor que cero.")
        return monto

    def validate_referencia(self, referencia):
        return referencia.strip()
