"""A fake risk API for trying the Streamlit app before the real FastAPI service is merged.

Run:  python scripts/mock_api.py        (listens on http://localhost:8000)
It follows docs/DEPLOYMENT_CONTRACT.md, but the scores are MADE UP from the input values.
They mean nothing. Never use this for the demo numbers.
"""
import csv
import io
import json
import zlib
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

DEFAULT_THRESHOLD = 0.25
REQUIRED = [
    "Industry_Sector", "Total_Assets", "Current_Assets", "Current_Liabilities", "Net_Income", "Revenue",
    "Operating_Income", "Return_on_Assets", "Working_Capital_Ratio", "Stock_Price_Close",
    "Volatility_Index", "GDP_Growth_Rate", "Interest_Rate", "Inflation_Rate",
]


def fake_score(record):
    """Deterministic made-up probability in [0, 1)."""
    return (zlib.crc32(json.dumps(record, sort_keys=True).encode()) % 1000) / 1000


class Handler(BaseHTTPRequestHandler):
    def send_json(self, status, payload):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def threshold(self):
        query = parse_qs(urlparse(self.path).query)
        return float(query["threshold"][0]) if "threshold" in query else DEFAULT_THRESHOLD

    def do_GET(self):
        if urlparse(self.path).path == "/health":
            self.send_json(200, {"status": "ok", "model_loaded": True, "threshold": DEFAULT_THRESHOLD})
        else:
            self.send_json(404, {"detail": "Not found"})

    def do_POST(self):
        path = urlparse(self.path).path
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        threshold = self.threshold()

        if path == "/predict":
            record = json.loads(body or b"{}")
            missing = [name for name in REQUIRED if name not in record]
            if missing:
                detail = [{"loc": ["body", name], "msg": "field required"} for name in missing]
                return self.send_json(422, {"detail": detail})
            probability = fake_score(record)
            return self.send_json(200, {"risk_probability": probability,
                                        "risk_label": int(probability >= threshold), "threshold": threshold})

        if path == "/predict/batch":
            boundary = self.headers["Content-Type"].split("boundary=")[1].encode()
            part = body.split(b"--" + boundary)[1]
            text = part.split(b"\r\n\r\n", 1)[1].rsplit(b"\r\n", 1)[0].decode()
            rows = list(csv.DictReader(io.StringIO(text)))
            if not rows:
                return self.send_json(400, {"detail": "The CSV file is empty."})
            missing = [name for name in REQUIRED if name not in rows[0]]
            if missing:
                return self.send_json(400, {"detail": "Missing columns: " + ", ".join(missing)})
            predictions = []
            for index, row in enumerate(rows):
                probability = fake_score({name: row[name] for name in REQUIRED})
                item = {"row": index, "risk_probability": probability, "risk_label": int(probability >= threshold)}
                if "Company_ID" in row:
                    item = {"Company_ID": row["Company_ID"], **item}
                predictions.append(item)
            return self.send_json(200, {"n_rows": len(rows), "n_at_risk": sum(p["risk_label"] for p in predictions),
                                        "predictions": predictions})

        self.send_json(404, {"detail": "Not found"})

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print("MOCK API on http://localhost:8000 - scores are fake. Press Ctrl+C to stop.")
    HTTPServer(("localhost", 8000), Handler).serve_forever()
