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


def generar_rut(numero):
    return f"{numero}-{calcular_dv(numero)}"


def limpiar_texto(texto):
    texto = unicodedata.normalize("NFKD", texto)
    texto = texto.encode("ascii", "ignore").decode("ascii")
    return texto.lower().replace(" ", "")


class Command(BaseCommand):
    help = "Genera CLIENTES de prueba"

    def add_arguments(self, parser):
        parser.add_argument("cantidad", type=int, nargs="?", default=100)

    def handle(self, *args, **options):

        fake = Faker("es_CL")

        cantidad = options["cantidad"]

        ruts_usados = set(Cliente.objects.values_list("rut", flat=True))
        emails_usados = set(Cliente.objects.values_list("email", flat=True))

        clientes = []

        while len(clientes) < cantidad:

            numero = fake.random_int(min=5000000, max=25999999)
            rut = generar_rut(numero)

            if rut in ruts_usados:
                continue

            nombre = fake.first_name_male()
            apellido = fake.last_name()

            email = (
                limpiar_texto(nombre)
                + "."
                + limpiar_texto(apellido)
                + str(fake.random_int(min=1, max=999999))
                + "@gmail.com"
            )

            if email in emails_usados:
                continue

            ruts_usados.add(rut)
            emails_usados.add(email)

            clientes.append(
                Cliente(
                    rut=rut,
                    nombre=f"{nombre} {apellido}",
                    email=email,
                    activo=fake.random_element(elements=[True] * 9 + [False])
                )
            )

        Cliente.objects.bulk_create(clientes, batch_size=1000)

        self.stdout.write(
            self.style.SUCCESS(
                f"{cantidad} clientes creados correctamente."
            )
        )