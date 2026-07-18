from django.core.management.base import BaseCommand
from django.db import transaction

from core.choices import Rol
from negocios.models import CentroCosto, Ciudad, CuentaContable, Negocio, Zona
from proveedores.models import Proveedor
from radicados.models import Radicado
from usuarios.models import Usuario


class Command(BaseCommand):
    help = "Crea datos de ejemplo para probar el flujo completo (zona, negocio, proveedor, usuarios de cada rol, radicado)."

    @transaction.atomic
    def handle(self, *args, **options):
        zona, _ = Zona.objects.get_or_create(nombre="Eje Cafetero", prefijo="C")
        ciudad, _ = Ciudad.objects.get_or_create(nombre="Manizales", departamento="Caldas")
        negocio, _ = Negocio.objects.get_or_create(
            codigo="PDV001", defaults={"nombre": "PDV Manizales Centro", "ciudad": ciudad, "zona": zona}
        )
        proveedor, _ = Proveedor.objects.get_or_create(
            nit="900123456-1", defaults={"nombre": "Refrigeración XYZ S.A.S."}
        )
        CuentaContable.objects.get_or_create(codigo="5135", defaults={"nombre": "Mantenimiento equipos"})
        CentroCosto.objects.get_or_create(codigo="CC01", defaults={"nombre": "Manizales Centro"})
        radicado, _ = Radicado.objects.get_or_create(
            numero="MC267587",
            defaults={"negocio": negocio, "descripcion": "Falla en cuarto frío", "fecha_radicado": "2026-07-01"},
        )

        def crear_usuario(username, rol, **extra):
            user, creado = Usuario.objects.get_or_create(username=username, defaults={"rol": rol, **extra})
            if creado:
                user.set_password("demo1234")
                user.save()
            return user, creado

        contratista, _ = crear_usuario("contratista_demo", Rol.CONTRATISTA, proveedor=proveedor)
        coordinador, _ = crear_usuario("coordinador_demo", Rol.COORDINADOR)
        coordinador.zonas.add(zona)
        jefe, _ = crear_usuario("jefe_demo", Rol.JEFE)
        jefe.zonas.add(zona)

        if not Usuario.objects.filter(is_superuser=True).exists():
            Usuario.objects.create_superuser("admin", "admin@example.com", "demo1234", rol=Rol.ADMINISTRADOR)
            self.stdout.write(self.style.SUCCESS("Superusuario: admin / demo1234"))

        self.stdout.write(self.style.SUCCESS(
            "Datos de ejemplo listos. Usuarios (todos con contraseña demo1234):\n"
            "  - contratista_demo (proveedor: Refrigeración XYZ)\n"
            "  - coordinador_demo (zona: Eje Cafetero)\n"
            "  - jefe_demo (zona: Eje Cafetero)\n"
            f"Radicado de prueba: {radicado.numero}"
        ))
