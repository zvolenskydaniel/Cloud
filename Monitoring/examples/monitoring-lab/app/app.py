import random
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

REQUESTS = Counter("app_requests_total", "Total HTTP requests", ["path", "status"])
LATENCY = Histogram("app_request_duration_seconds", "Request duration", ["path"])


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/metrics":
            self.reply(200, generate_latest(), CONTENT_TYPE_LATEST)
            return

        start = time.time()
        path = self.path if self.path in ("/", "/slow", "/error") else "other"

        if path == "/":
            status, body = 200, b"OK\n"
        elif path == "/slow":
            time.sleep(random.uniform(0.5, 2.0))
            status, body = 200, b"Slow response\n"
        elif path == "/error":
            status, body = 500, b"Simulated error\n"
        else:
            status, body = 404, b"Not found\n"

        self.reply(status, body, "text/plain")
        REQUESTS.labels(path=path, status=str(status)).inc()
        LATENCY.labels(path=path).observe(time.time() - start)

    def reply(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.end_headers()
        self.wfile.write(body)


ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
