"""
Formularios del Sistema de Tarjetas.

Se usan django.forms para centralizar la validación de los datos de entrada
de los formularios administrativos (usuarios, clientes, bancos, tarjetas,
instrumentos y movimientos): que el RUT no se repita, que las contraseñas
coincidan, que el monto sea positivo, etc. Esto responde al indicador 1.1.2.
El guardado en la base de datos se hace en views.py con el ORM.
"""
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Banco, Cliente, InstrumentoFinanciero, Movimiento, Tarjeta


# ---------------------------------------------------------------------------
# Usuarios del sistema (modelo User de Django)
# ---------------------------------------------------------------------------
class UsuarioCrearForm(UserCreationForm):
    """UserCreationForm ya trae los campos de contraseña (password1 y password2)
    y valida que coincidan."""

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ["username", "first_name", "last_name", "email", "is_active"]
        labels = {
            "username": "Nombre de usuario",
            "first_name": "Nombre",
            "last_name": "Apellido",
            "email": "Correo",
            "is_active": "Activo",
        }


class UsuarioEditarForm(forms.ModelForm):
    """Al editar no se cambia la contraseña, solo los datos del usuario."""

    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email", "is_active"]
        labels = UsuarioCrearForm.Meta.labels


# ---------------------------------------------------------------------------
# Entidades del caso
# ---------------------------------------------------------------------------
class ClienteForm(forms.ModelForm):
    class Meta:
        model = Cliente
        fields = ["rut", "nombre", "email", "activo"]
        labels = {"rut": "RUT", "nombre": "Nombre completo", "email": "Correo", "activo": "Activo"}
        widgets = {"rut": forms.TextInput(attrs={"placeholder": "12345678-9"})}


class BancoForm(forms.ModelForm):
    class Meta:
        model = Banco
        fields = ["nombre", "codigo"]
        labels = {"nombre": "Nombre", "codigo": "Código"}
        widgets = {"codigo": forms.TextInput(attrs={"placeholder": "Ej: MACH"})}


class TarjetaForm(forms.ModelForm):
    # El cliente se escribe por RUT en vez de elegirlo en una lista,
    # porque una lista con miles de clientes sería imposible de usar.
    cliente = forms.ModelChoiceField(
        queryset=Cliente.objects.all(),
        to_field_name="rut",
        label="RUT del cliente",
        widget=forms.TextInput(attrs={"placeholder": "12345678-9"}),
        error_messages={"invalid_choice": "No existe un cliente con ese RUT."},
    )

    class Meta:
        model = Tarjeta
        fields = ["cliente", "numero_enmascarado", "saldo", "estado"]
        labels = {"numero_enmascarado": "Número enmascarado", "saldo": "Saldo", "estado": "Estado"}
        widgets = {"numero_enmascarado": forms.TextInput(attrs={"placeholder": "**** **** **** 1234"})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Al editar, mostrar el RUT del cliente (y no su id interno)
        if self.instance.pk:
            self.initial["cliente"] = self.instance.cliente.rut


class InstrumentoExternoForm(forms.ModelForm):
    """Solo los instrumentos externos se crean a mano.
    Los internos se crean solos al crear una tarjeta."""

    class Meta:
        model = InstrumentoFinanciero
        fields = ["banco", "identificador_externo", "tipo"]
        labels = {"banco": "Institución", "identificador_externo": "Identificador externo", "tipo": "Tipo"}
        widgets = {"identificador_externo": forms.TextInput(attrs={"placeholder": "Ej: MACH-1234567890"})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["banco"].queryset = Banco.objects.exclude(codigo="INTERNO").order_by("nombre")
        self.fields["tipo"].choices = [c for c in InstrumentoFinanciero.TIPOS if c[0] != "tarjeta"]
        self.fields["identificador_externo"].required = True


def buscar_instrumento(texto):
    """Si el texto es un número, busca la tarjeta interna con ese ID.
    Si no, busca un instrumento externo con ese identificador."""
    texto = (texto or "").strip()
    if texto.isdigit():
        return InstrumentoFinanciero.objects.filter(tarjeta_id=int(texto)).first()
    return InstrumentoFinanciero.objects.filter(identificador_externo=texto).first()


class MovimientoForm(forms.ModelForm):
    origen = forms.CharField(
        label="Origen",
        help_text="ID de una tarjeta interna (ej: 15) o identificador externo (ej: MACH-1234567890).",
    )
    destino = forms.CharField(
        label="Destino",
        help_text="ID de una tarjeta interna o identificador externo.",
    )
    monto = forms.DecimalField(label="Monto", min_value=1, max_digits=15, decimal_places=2)

    class Meta:
        model = Movimiento
        fields = ["origen", "destino", "monto", "estado"]
        labels = {"estado": "Estado"}

    def clean_origen(self):
        instrumento = buscar_instrumento(self.cleaned_data["origen"])
        if instrumento is None:
            raise forms.ValidationError("No existe ese instrumento de origen.")
        return instrumento

    def clean_destino(self):
        instrumento = buscar_instrumento(self.cleaned_data["destino"])
        if instrumento is None:
            raise forms.ValidationError("No existe ese instrumento de destino.")
        return instrumento

    def clean(self):
        datos = super().clean()
        origen = datos.get("origen")
        destino = datos.get("destino")
        if origen and destino:
            if origen == destino:
                raise forms.ValidationError("El origen y el destino no pueden ser el mismo.")
            if not origen.es_interno and not destino.es_interno:
                raise forms.ValidationError(
                    "Al menos uno de los dos debe ser una tarjeta interna del sistema."
                )
        return datos


class MovimientoEstadoForm(forms.ModelForm):
    """Un movimiento financiero no se reescribe: solo se puede cambiar su estado."""

    class Meta:
        model = Movimiento
        fields = ["estado"]
        labels = {"estado": "Estado"}