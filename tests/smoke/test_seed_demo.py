"""Pruebas del seed sin red ni bases persistentes."""

import io
import unittest
from contextlib import redirect_stderr
from unittest.mock import patch

from scripts import seed_demo as seed


class SeedDemoTest(unittest.TestCase):
    def setUp(self):
        self.filas = {"clientes": [], "pedidos": []}

    def api(self, servicio, datos=None):
        filas = self.filas[servicio]
        if datos is None:
            return filas.copy()
        fila = {"id": 100 + len(filas) * 5, **datos}
        filas.append(fila)
        return fila

    def test_dos_inicios(self):
        with patch.object(seed, "pedir", self.api):
            self.assertEqual(seed.sembrar(), (8, 16))
            self.assertEqual(seed.sembrar(), (0, 0))
        clientes = self.filas["clientes"]
        pedidos = self.filas["pedidos"]
        self.assertEqual(len({c["email"] for c in clientes}), 8)
        self.assertEqual(len({(p["cliente_id"], p["descripcion"]) for p in pedidos}), 16)
        self.assertTrue(all(p["valor"] > 0 for p in pedidos))
        for cliente in clientes:
            self.assertIn(sum(p["cliente_id"] == cliente["id"] for p in pedidos), (1, 2, 3))

    def test_reutiliza_id_real_y_no_reemplaza_pedidos(self):
        self.filas["clientes"].append({"id": 73, "nombre": "Café Luma", "email": "demo.luma@example.com"})
        self.filas["pedidos"].append({"cliente_id": 73, "descripcion": "Tinto grande", "valor": 999})
        with patch.object(seed, "pedir", self.api):
            self.assertEqual(seed.sembrar(), (7, 15))
        propios = [p for p in self.filas["pedidos"] if p["cliente_id"] == 73]
        self.assertEqual([p["valor"] for p in propios], [999, 12000])

    def test_correo_ajeno_no_recibe_pedidos(self):
        ajeno = {"id": 23, "nombre": "Otro cliente", "email": "demo.luma@example.com"}
        self.filas["clientes"].append(ajeno.copy())
        with patch.object(seed, "pedir", self.api), redirect_stderr(io.StringIO()) as aviso:
            self.assertEqual(seed.sembrar(), (7, 14))
        self.assertIn("correo en uso", aviso.getvalue())
        self.assertEqual(self.filas["clientes"][0], ajeno)
        self.assertFalse(any(p["cliente_id"] == 23 for p in self.filas["pedidos"]))

    def test_conflicto_entre_consulta_y_alta(self):
        def ocupado(servicio, datos=None):
            if servicio == "clientes" and datos and datos["nombre"] == "Café Luma":
                self.filas["clientes"].append({"id": 13, **datos})
                return None
            return self.api(servicio, datos)

        with patch.object(seed, "pedir", ocupado):
            self.assertEqual(seed.sembrar(), (7, 16))
        self.assertEqual(sum(p["cliente_id"] == 13 for p in self.filas["pedidos"]), 2)

    def test_reanuda_una_carga_parcial(self):
        def interrumpir(servicio, datos=None):
            if servicio == "pedidos" and len(self.filas[servicio]) == 4:
                raise TimeoutError
            return self.api(servicio, datos)

        with patch.object(seed, "pedir", interrumpir), self.assertRaises(TimeoutError):
            seed.sembrar()
        with patch.object(seed, "pedir", self.api):
            self.assertEqual(seed.sembrar()[1], 12)
            self.assertEqual(seed.sembrar(), (0, 0))

    def test_rechaza_redirecciones_y_errores_http(self):
        for estado in (302, 500):
            with patch.object(seed, "HTTPConnection") as conexion, self.assertRaisesRegex(RuntimeError, str(estado)):
                conexion.return_value.getresponse.return_value.status = estado
                seed.sembrar()
            conexion.assert_called_once_with("clientes", 8000, timeout=10)
            conexion.return_value.close.assert_called_once()
