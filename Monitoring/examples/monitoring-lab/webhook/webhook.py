import json
from http.server import BaseHTTPRequestHandler, HTTPServer


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        for alert in data["alerts"]:
            print(
                f'[{alert["status"].upper()}] {alert["labels"]["alertname"]} '
                f'({alert["labels"].get("severity", "-")}): '
                f'{alert["annotations"].get("summary", "")}'
            )
        self.send_response(200)
        self.end_headers()


HTTPServer(("0.0.0.0", 5001), Handler).serve_forever()
