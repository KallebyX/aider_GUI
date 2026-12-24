"""Focused compatibility checks for the browser security dependency pins."""
import http.server
import subprocess
import sys
import threading
import unittest


class SecurityDependencySmoke(unittest.TestCase):
    def test_streamlit_generated_protobufs_roundtrip(self):
        # Isolate generated classes from Streamlit app startup; no provider calls.
        source = """
import importlib.util
import sys
import types
spec = importlib.util.find_spec("streamlit")
assert spec and spec.submodule_search_locations
pkg = types.ModuleType("streamlit")
pkg.__path__ = list(spec.submodule_search_locations)
sys.modules["streamlit"] = pkg
from streamlit.proto.Text_pb2 import Text
from streamlit.proto.ForwardMsg_pb2 import ForwardMsg
text = Text(body="synthetic QA")
assert Text.FromString(text.SerializeToString()).body == "synthetic QA"
msg = ForwardMsg()
assert ForwardMsg.FromString(msg.SerializeToString()) == msg
"""
        subprocess.run([sys.executable, "-c", source], check=True, timeout=15)

    def test_urllib3_roundtrip_loopback_only(self):
        import urllib3

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"synthetic QA")

            def log_message(self, *args):
                pass

        server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            response = urllib3.PoolManager().request(
                "GET", f"http://127.0.0.1:{server.server_port}/", timeout=2
            )
            self.assertEqual(response.status, 200)
            self.assertEqual(response.data, b"synthetic QA")
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
