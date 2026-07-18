from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase

from core.choices import EstadoCotizacion, Rol, TipoCotizacion
from cotizaciones.models import Cotizacion, ItemCotizacion
from negocios.models import CentroCosto, Ciudad, CuentaContable, Negocio, Zona
from ordenes.models import ConsecutivoZona, OrdenServicio
from ordenes.services import aprobar_cotizacion_coordinador, devolver_cotizacion
from proveedores.models import Proveedor
from radicados.models import Radicado
from usuarios.models import Usuario


class FlujoConsecutivoTest(TestCase):
    def setUp(self):
        self.zona_centro = Zona.objects.create(nombre="Eje Cafetero", prefijo="C")
        self.ciudad = Ciudad.objects.create(nombre="Manizales", departamento="Caldas")
        self.negocio = Negocio.objects.create(
            nombre="PDV Manizales Centro", codigo="PDV001",
            ciudad=self.ciudad, zona=self.zona_centro,
        )
        self.proveedor = Proveedor.objects.create(nombre="Refrigeración XYZ", nit="900123456-1")
        self.coordinador = Usuario.objects.create_user(
            username="coordinador1", password="x", rol=Rol.COORDINADOR
        )
        self.cuenta = CuentaContable.objects.create(codigo="5135", nombre="Mantenimiento equipos")
        self.centro_costo = CentroCosto.objects.create(codigo="CC01", nombre="Manizales Centro")

        self.radicado = Radicado.objects.create(
            numero="MC267587", negocio=self.negocio,
            descripcion="Falla en cuarto frío", fecha_radicado="2026-07-01",
        )

    def _crear_cotizacion_pendiente(self):
        cot = Cotizacion.objects.create(
            radicado=self.radicado, proveedor=self.proveedor,
            tipo=TipoCotizacion.CORRECTIVO,
            estado=EstadoCotizacion.PENDIENTE_COORDINADOR,
            descripcion="Cambio de compresor",
        )
        ItemCotizacion.objects.create(
            cotizacion=cot, descripcion="Compresor 2HP", cantidad=1,
            unidad="UND", valor_unitario=Decimal("1500000"),
        )
        return cot

    def test_no_existe_consecutivo_mientras_esta_pendiente(self):
        """Regla de oro: sin aprobación de coordinador, no hay consecutivo."""
        cot = self._crear_cotizacion_pendiente()
        self.assertFalse(hasattr(cot, "orden"))
        self.assertEqual(ConsecutivoZona.objects.count(), 0)

    def test_devolver_no_genera_consecutivo(self):
        cot = self._crear_cotizacion_pendiente()
        devolver_cotizacion(cotizacion=cot, coordinador=self.coordinador, motivo="Falta soporte")
        cot.refresh_from_db()
        self.assertEqual(cot.estado, EstadoCotizacion.DEVUELTA)
        self.assertFalse(OrdenServicio.objects.exists())

    def test_aprobar_genera_consecutivo_con_prefijo_de_zona(self):
        cot = self._crear_cotizacion_pendiente()
        orden = aprobar_cotizacion_coordinador(
            cotizacion=cot, coordinador=self.coordinador, zona=self.zona_centro,
            cuenta_contable=self.cuenta, centro_costo=self.centro_costo,
        )
        self.assertEqual(orden.consecutivo, "C1")
        self.assertEqual(orden.encargado, self.coordinador)
        self.assertEqual(orden.subtotal, Decimal("1500000"))
        cot.refresh_from_db()
        self.assertEqual(cot.estado, EstadoCotizacion.APROBADA_COORDINADOR)

    def test_consecutivos_incrementan_y_nunca_se_repiten(self):
        numeros = []
        for _ in range(3):
            cot = self._crear_cotizacion_pendiente()
            orden = aprobar_cotizacion_coordinador(
                cotizacion=cot, coordinador=self.coordinador, zona=self.zona_centro,
                cuenta_contable=self.cuenta, centro_costo=self.centro_costo,
            )
            numeros.append(orden.consecutivo)
        self.assertEqual(numeros, ["C1", "C2", "C3"])

    def test_no_se_puede_aprobar_dos_veces_la_misma_cotizacion(self):
        cot = self._crear_cotizacion_pendiente()
        aprobar_cotizacion_coordinador(
            cotizacion=cot, coordinador=self.coordinador, zona=self.zona_centro,
            cuenta_contable=self.cuenta, centro_costo=self.centro_costo,
        )
        with self.assertRaises(ValidationError):
            aprobar_cotizacion_coordinador(
                cotizacion=cot, coordinador=self.coordinador, zona=self.zona_centro,
                cuenta_contable=self.cuenta, centro_costo=self.centro_costo,
            )

    def test_un_radicado_puede_generar_varias_ordenes(self):
        """Un mismo radicado -> N cotizaciones -> N órdenes distintas."""
        cot1 = self._crear_cotizacion_pendiente()
        cot2 = self._crear_cotizacion_pendiente()
        orden1 = aprobar_cotizacion_coordinador(
            cotizacion=cot1, coordinador=self.coordinador, zona=self.zona_centro,
            cuenta_contable=self.cuenta, centro_costo=self.centro_costo,
        )
        orden2 = aprobar_cotizacion_coordinador(
            cotizacion=cot2, coordinador=self.coordinador, zona=self.zona_centro,
            cuenta_contable=self.cuenta, centro_costo=self.centro_costo,
        )
        self.assertEqual(self.radicado.cotizaciones.count(), 2)
        self.assertNotEqual(orden1.consecutivo, orden2.consecutivo)


from django.test import Client


class FlujoWebIntegracionTest(TestCase):
    """
    Simula el flujo completo pasando por las vistas HTTP reales (no
    solo por el service layer), para detectar errores de plantillas,
    urls o permisos que los tests unitarios de arriba no cubren.
    """

    def setUp(self):
        self.zona = Zona.objects.create(nombre="Eje Cafetero", prefijo="C")
        ciudad = Ciudad.objects.create(nombre="Manizales", departamento="Caldas")
        self.negocio = Negocio.objects.create(
            nombre="PDV Manizales Centro", codigo="PDV001", ciudad=ciudad, zona=self.zona
        )
        self.proveedor = Proveedor.objects.create(nombre="Refrigeración XYZ", nit="900123456-1")
        self.cuenta = CuentaContable.objects.create(codigo="5135", nombre="Mantenimiento")
        self.centro_costo = CentroCosto.objects.create(codigo="CC01", nombre="Manizales Centro")
        self.radicado = Radicado.objects.create(
            numero="MC267587", negocio=self.negocio, descripcion="Falla", fecha_radicado="2026-07-01"
        )

        self.contratista = Usuario.objects.create_user(
            username="contratista1", password="clave123", rol=Rol.CONTRATISTA, proveedor=self.proveedor
        )
        self.coordinador = Usuario.objects.create_user(
            username="coord1", password="clave123", rol=Rol.COORDINADOR
        )
        self.coordinador.zonas.add(self.zona)
        self.jefe = Usuario.objects.create_user(username="jefe1", password="clave123", rol=Rol.JEFE)
        self.jefe.zonas.add(self.zona)

    def test_flujo_completo_por_vistas_http(self):
        client = Client()

        # 1) Contratista inicia sesión y ve su lista vacía
        self.assertTrue(client.login(username="contratista1", password="clave123"))
        resp = client.get("/cotizaciones/")
        self.assertEqual(resp.status_code, 200)

        # 2) Crea una cotización (con 1 item) vía POST al formulario real
        resp = client.post("/cotizaciones/nueva/", data={
            "radicado": self.radicado.pk,
            "tipo": "CORRECTIVO",
            "descripcion": "Cambio de compresor",
            "diagnostico": "",
            "observaciones": "",
            "items-TOTAL_FORMS": "1",
            "items-INITIAL_FORMS": "0",
            "items-MIN_NUM_FORMS": "1",
            "items-MAX_NUM_FORMS": "1000",
            "items-0-descripcion": "Compresor 2HP",
            "items-0-cuenta_contable": "",
            "items-0-cantidad": "1",
            "items-0-unidad": "UND",
            "items-0-valor_unitario": "1500000",
        })
        self.assertEqual(resp.status_code, 302)
        cot = Cotizacion.objects.get(radicado=self.radicado)
        self.assertEqual(cot.estado, EstadoCotizacion.BORRADOR)

        # 3) Enviar al coordinador
        resp = client.post(f"/cotizaciones/{cot.pk}/enviar/")
        self.assertEqual(resp.status_code, 302)
        cot.refresh_from_db()
        self.assertEqual(cot.estado, EstadoCotizacion.PENDIENTE_COORDINADOR)
        client.logout()

        # 4) Coordinador la ve en su bandeja y la aprueba
        self.assertTrue(client.login(username="coord1", password="clave123"))
        resp = client.get("/ordenes/coordinador/")
        self.assertContains(resp, "MC267587")

        item = cot.items.first()
        resp = client.post(f"/ordenes/coordinador/{cot.pk}/revisar/", data={
            "accion": "aprobar",
            "cuenta_contable": self.cuenta.pk,
            "centro_costo": self.centro_costo.pk,
            "items_cuenta-TOTAL_FORMS": "1",
            "items_cuenta-INITIAL_FORMS": "1",
            "items_cuenta-MIN_NUM_FORMS": "0",
            "items_cuenta-MAX_NUM_FORMS": "1000",
            "items_cuenta-0-id": item.pk,
            "items_cuenta-0-cuenta_contable": self.cuenta.pk,
        })
        self.assertEqual(resp.status_code, 302)
        cot.refresh_from_db()
        self.assertEqual(cot.estado, EstadoCotizacion.APROBADA_COORDINADOR)
        orden = cot.orden
        self.assertEqual(orden.consecutivo, "C1")
        self.assertEqual(orden.estado, EstadoCotizacion.PENDIENTE_JEFE)
        item.refresh_from_db()
        self.assertEqual(item.cuenta_contable_id, self.cuenta.pk)
        client.logout()

        # 5) Jefe la ve en su bandeja y la aprueba definitivamente
        self.assertTrue(client.login(username="jefe1", password="clave123"))
        resp = client.get("/ordenes/jefe/")
        self.assertContains(resp, "C1")

        resp = client.post(f"/ordenes/jefe/{orden.pk}/revisar/", data={"accion": "aprobar"})
        self.assertEqual(resp.status_code, 302)
        orden.refresh_from_db()
        self.assertEqual(orden.estado, EstadoCotizacion.APROBADA)

        # 6) Aparece en el listado general de órdenes emitidas
        resp = client.get("/ordenes/")
        self.assertContains(resp, "C1")


class PDFOrdenTest(TestCase):
    def setUp(self):
        self.zona = Zona.objects.create(nombre="Eje Cafetero", prefijo="C")
        self.ciudad = Ciudad.objects.create(nombre="Manizales", departamento="Caldas")
        self.negocio = Negocio.objects.create(
            nombre="PDV Manizales Centro", codigo="PDV001", ciudad=self.ciudad, zona=self.zona
        )
        self.proveedor = Proveedor.objects.create(nombre="Refrigeración XYZ", nit="900123456-1")
        self.coordinador = Usuario.objects.create_user(
            username="coordinador1", password="clave123", rol=Rol.COORDINADOR
        )
        self.coordinador.zonas.add(self.zona)
        self.cuenta = CuentaContable.objects.create(codigo="5135", nombre="Mantenimiento equipos")
        self.centro_costo = CentroCosto.objects.create(codigo="CC01", nombre="Manizales Centro")
        self.radicado = Radicado.objects.create(
            numero="MC267587", negocio=self.negocio, descripcion="Falla en cuarto frío", fecha_radicado="2026-07-01",
        )
        cot = Cotizacion.objects.create(
            radicado=self.radicado, proveedor=self.proveedor, tipo=TipoCotizacion.CORRECTIVO,
            estado=EstadoCotizacion.PENDIENTE_COORDINADOR, descripcion="Cambio de compresor",
        )
        ItemCotizacion.objects.create(
            cotizacion=cot, descripcion="Compresor 2HP", cantidad=1, unidad="UND",
            valor_unitario=Decimal("1500000"),
        )
        self.orden = aprobar_cotizacion_coordinador(
            cotizacion=cot, coordinador=self.coordinador, zona=self.zona,
            cuenta_contable=self.cuenta, centro_costo=self.centro_costo,
        )

    def test_pdf_se_genera_como_bytes_validos(self):
        from ordenes.pdf import generar_pdf_orden
        pdf_bytes = generar_pdf_orden(self.orden)
        self.assertTrue(pdf_bytes.startswith(b"%PDF"))
        self.assertGreater(len(pdf_bytes), 1000)

    def test_descarga_pdf_por_http_coordinador_de_la_zona(self):
        client = Client()
        client.login(username="coordinador1", password="clave123")
        resp = client.get(f"/ordenes/{self.orden.pk}/pdf/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp["Content-Type"], "application/pdf")
        self.assertTrue(resp.content.startswith(b"%PDF"))

    def test_contratista_de_otro_proveedor_no_puede_ver_el_pdf(self):
        otro_proveedor = Proveedor.objects.create(nombre="Otro Proveedor", nit="800999888-1")
        otro_contratista = Usuario.objects.create_user(
            username="otro_contratista", password="clave123", rol=Rol.CONTRATISTA, proveedor=otro_proveedor
        )
        client = Client()
        client.login(username="otro_contratista", password="clave123")
        resp = client.get(f"/ordenes/{self.orden.pk}/pdf/")
        self.assertEqual(resp.status_code, 403)


class CuentaContablePorItemTest(TestCase):
    """
    El Coordinador debe poder asignar una cuenta contable DISTINTA a
    cada ítem de la cotización (no una sola cuenta para toda la
    Orden), y cada fila debe guardarse en el ítem correcto.
    """

    def setUp(self):
        self.zona = Zona.objects.create(nombre="Eje Cafetero", prefijo="C")
        ciudad = Ciudad.objects.create(nombre="Manizales", departamento="Caldas")
        self.negocio = Negocio.objects.create(
            nombre="PDV Manizales Centro", codigo="PDV001", ciudad=ciudad, zona=self.zona
        )
        self.proveedor = Proveedor.objects.create(nombre="Refrigeración XYZ", nit="900123456-1")
        self.coordinador = Usuario.objects.create_user(
            username="coord1", password="clave123", rol=Rol.COORDINADOR
        )
        self.coordinador.zonas.add(self.zona)
        self.cuenta_repuestos = CuentaContable.objects.create(codigo="5135", nombre="Repuestos")
        self.cuenta_mano_obra = CuentaContable.objects.create(codigo="5136", nombre="Mano de obra")
        self.centro_costo = CentroCosto.objects.create(codigo="CC01", nombre="Manizales Centro")
        self.radicado = Radicado.objects.create(
            numero="MC267587", negocio=self.negocio, descripcion="Falla", fecha_radicado="2026-07-01",
        )
        self.cot = Cotizacion.objects.create(
            radicado=self.radicado, proveedor=self.proveedor, tipo=TipoCotizacion.CORRECTIVO,
            estado=EstadoCotizacion.PENDIENTE_COORDINADOR, descripcion="Cambio de compresor",
        )
        self.item_repuesto = ItemCotizacion.objects.create(
            cotizacion=self.cot, descripcion="Compresor 2HP", cantidad=1, unidad="UND",
            valor_unitario=Decimal("1500000"),
        )
        self.item_mano_obra = ItemCotizacion.objects.create(
            cotizacion=self.cot, descripcion="Instalación", cantidad=4, unidad="HR",
            valor_unitario=Decimal("80000"),
        )

    def test_cada_item_guarda_su_propia_cuenta_contable(self):
        client = Client()
        client.login(username="coord1", password="clave123")
        resp = client.post(f"/ordenes/coordinador/{self.cot.pk}/revisar/", data={
            "accion": "aprobar",
            "cuenta_contable": self.cuenta_repuestos.pk,
            "centro_costo": self.centro_costo.pk,
            "items_cuenta-TOTAL_FORMS": "2",
            "items_cuenta-INITIAL_FORMS": "2",
            "items_cuenta-MIN_NUM_FORMS": "0",
            "items_cuenta-MAX_NUM_FORMS": "1000",
            "items_cuenta-0-id": self.item_repuesto.pk,
            "items_cuenta-0-cuenta_contable": self.cuenta_repuestos.pk,
            "items_cuenta-1-id": self.item_mano_obra.pk,
            "items_cuenta-1-cuenta_contable": self.cuenta_mano_obra.pk,
        })
        self.assertEqual(resp.status_code, 302)

        self.item_repuesto.refresh_from_db()
        self.item_mano_obra.refresh_from_db()
        self.assertEqual(self.item_repuesto.cuenta_contable_id, self.cuenta_repuestos.pk)
        self.assertEqual(self.item_mano_obra.cuenta_contable_id, self.cuenta_mano_obra.pk)

    def test_contratista_ya_no_puede_asignar_cuenta_contable_al_crear(self):
        """cuenta_contable ya no forma parte del formulario del contratista."""
        from cotizaciones.forms import ItemCotizacionForm
        self.assertNotIn("cuenta_contable", ItemCotizacionForm.Meta.fields)
