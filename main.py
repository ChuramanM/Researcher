"""main.py — HTTP entry point for Google Cloud Run.

Cloud Scheduler sends a POST request here every Monday at 8:00 AM,
which triggers the full literature review pipeline.
"""

import os
import sys
import logging
from http.server import HTTPServer, BaseHTTPRequestHandler
import threading

# Import the orchestrator's main function
from orchestrator_agent import main as run_pipeline

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        """Cloud Scheduler triggers via POST."""
        self._run()

    def do_GET(self):
        """Allow manual browser trigger for testing."""
        self._run()

    def _run(self):
        logger.info("Pipeline triggered via HTTP")
        try:
            exit_code = run_pipeline()
            if exit_code == 0:
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"Literature review pipeline completed successfully.")
            else:
                self.send_response(500)
                self.end_headers()
                self.wfile.write(b"Pipeline completed with errors. Check logs.")
        except Exception as e:
            logger.error(f"Pipeline error: {e}")
            self.send_response(500)
            self.end_headers()
            self.wfile.write(f"Pipeline error: {str(e)}".encode())

    def log_message(self, format, *args):
        # Suppress default HTTP server logs (we use our own logger)
        pass


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    server = HTTPServer(("0.0.0.0", port), Handler)
    logger.info(f"Server listening on port {port}")
    server.serve_forever()
