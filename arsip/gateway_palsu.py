"""Bab 16.3 - Gateway IPFS palsu untuk percobaan: apa pun CID yang diminta, ia mengirim berkas lain.

Jalankan: python arsip/gateway_palsu.py <berkas-pengganti>   (mendengarkan di http://127.0.0.1:8081)"""
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

PENGGANTI = Path(sys.argv[1]).read_bytes()


class GatewayPalsu(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Length", str(len(PENGGANTI)))
        self.end_headers()
        self.wfile.write(PENGGANTI)  # tidak peduli CID yang diminta

    def log_message(self, *argumen):
        pass  # tidak mencetak catatan setiap permintaan


print("Gateway palsu berjalan di http://127.0.0.1:8081")
HTTPServer(("127.0.0.1", 8081), GatewayPalsu).serve_forever()
