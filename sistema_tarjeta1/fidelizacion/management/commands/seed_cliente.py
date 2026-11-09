from django.core.management.base import BaseCommand
from fidelizacion.models import Cliente
from faker import Faker
import unicodedata


def calcular_dv(numero):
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


def generar_run(numero):
    return f"{numero}-{calcular_dv(numero)}"


def limpiar_texto(texto):
    texto = unicodedata.normalize("NFKD", texto)
    texto = texto.encode("ascii", "ignore").decode("ascii")
    return texto.lower().replace(" ", "")


class Command(BaseCommand):
    help = "Genera CLIENTE de prueba"

    def handle(self, *args, **kwargs):

        fake = Faker("es_CL")

        for i in range(8000):

            numero = fake.unique.random_int(
                min=5000000,
                max=25999999
            )

            nombre = fake.first_name_male()
            apellido = fake.last_name()

            correo = (
                limpiar_texto(nombre)
                + "."
                + limpiar_texto(apellido)
                + str(fake.unique.random_int(min=1, max=9999))
                + "@gmail.com"
            )

            Cliente.objects.create(
                run=generar_run(numero),

                nombre=nombre,

                apellido=apellido,

                telefono=fake.numerify("+569########"),

                correo=correo,

                estado=fake.boolean()
            )

        self.stdout.write(
            self.style.SUCCESS(
                "Clientes creados correctamente."
            )
        )