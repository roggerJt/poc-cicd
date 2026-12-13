"""Pruebas de la comprobación de cabeceras de produccion.py, contra un servidor local efímero."""

import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import produccion


class _Manejador(BaseHTTPRequestHandler):
    cabeceras: dict = {}

    def do_GET(self):  # noqa: N802 - nombre de la API de http.server
        self.send_response(200)
        for nombre, valor in self.cabeceras.items():
            self.send_header(nombre, valor)
        self.end_headers()
        self.wfile.write(b"Clientes y pedidos")

    def log_message(self, *_):
        pass


class PruebaCabeceras(unittest.TestCase):
    def servir(self, cabeceras):
        manejador = type("Manejador", (_Manejador,), {"cabeceras": cabeceras})
        servidor = ThreadingHTTPServer(("127.0.0.1", 0), manejador)
        threading.Thread(target=servidor.serve_forever, daemon=True).start()
        self.addCleanup(servidor.server_close)
        self.addCleanup(servidor.shutdown)
        return f"http://127.0.0.1:{servidor.server_address[1]}"

    def test_cabeceras_completas(self):
        produccion.comprobar_cabeceras(self.servir(dict(produccion.CABECERAS)), "/")

    def test_falta_una_cabecera_es_fallo_definitivo(self):
        incompletas = {k: v for k, v in produccion.CABECERAS.items() if k != "Cross-Origin-Embedder-Policy"}
        with self.assertRaises(SystemExit) as ctx:
            produccion.comprobar_cabeceras(self.servir(incompletas), "/")
        self.assertEqual(ctx.exception.code, 1)

    def test_valor_distinto_es_fallo_definitivo(self):
        cambiadas = dict(produccion.CABECERAS, **{"Cross-Origin-Opener-Policy": "unsafe-none"})
        with self.assertRaises(SystemExit) as ctx:
            produccion.comprobar_cabeceras(self.servir(cambiadas), "/")
        self.assertEqual(ctx.exception.code, 1)

    def test_sin_conexion_es_transitorio(self):
        servidor = ThreadingHTTPServer(("127.0.0.1", 0), _Manejador)
        puerto = servidor.server_address[1]
        servidor.server_close()  # puerto libre: conexión rechazada
        with self.assertRaises(SystemExit) as ctx:
            produccion.comprobar_cabeceras(f"http://127.0.0.1:{puerto}", "/")
        self.assertEqual(ctx.exception.code, produccion.TRANSITORIO)


if __name__ == "__main__":
    unittest.main()
