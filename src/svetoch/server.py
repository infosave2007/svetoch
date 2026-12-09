"""HTTPS/HTTP remote-control server for Svetoch optical experiments."""

from __future__ import annotations

import datetime
import json
import socket
import ssl
import subprocess
import threading
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from .catalog import count_stages, discover_stages
from .paths import get_app_dir, get_default_data_dir


def create_initial_state(default_lang: str = "ru") -> dict[str, Any]:
    """Return a fresh server session state dictionary."""
    return {
        "phone_connected": False,
        "phone_last_seen": None,
        "running": False,
        "stage": "",
        "progress": 0,
        "logs": [],
        "results": None,
        "last_update": None,
        "pending_cmd": None,
        "pending_stages": "",
        "default_lang": default_lang,
        "pattern": None,
        "stage_results": {},
    }


def generate_cert(cert_path: Path, key_path: Path) -> None:
    """Generate a self-signed TLS certificate using OpenSSL if absent."""
    if cert_path.is_file() and key_path.is_file():
        return
    cert_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        subprocess.run(
            [
                "openssl",
                "req",
                "-x509",
                "-newkey",
                "rsa:2048",
                "-keyout",
                str(key_path),
                "-out",
                str(cert_path),
                "-days",
                "365",
                "-nodes",
                "-subj",
                "/CN=Svetoch-PoC",
            ],
            check=True,
            capture_output=True,
        )
    except FileNotFoundError as exc:
        raise RuntimeError(
            "OpenSSL executable not found; install openssl or run with --no-tls."
        ) from exc
    except subprocess.CalledProcessError as exc:
        stderr = (exc.stderr or b"").decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"Failed to generate self-signed certificate: {stderr}") from exc


def _resolve_stage_subpath(app_dir: Path, url_path: str) -> Path | None:
    """Resolve ``/stages/...`` strictly inside ``app_dir/stages``."""
    stages_root = (app_dir / "stages").resolve()
    rel = url_path.lstrip("/")
    candidate = (app_dir / rel).resolve()
    try:
        candidate.relative_to(stages_root)
    except ValueError:
        return None
    return candidate


def _detect_lan_ip() -> str:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("8.8.8.8", 80))
        return sock.getsockname()[0]
    except OSError:
        return "localhost"
    finally:
        sock.close()


class SvetochHTTPServer(HTTPServer):
    """HTTPServer holding isolated runtime paths, state, and lock."""

    allow_reuse_address = True

    def __init__(
        self,
        server_address: tuple[str, int],
        app_dir: Path,
        data_dir: Path,
        default_lang: str = "ru",
        quiet: bool = False,
    ) -> None:
        self.app_dir = app_dir
        self.data_dir = data_dir
        self.logs_dir = data_dir / "logs"
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        self.state = create_initial_state(default_lang=default_lang)
        self.lock = threading.Lock()
        self.quiet = quiet
        super().__init__(server_address, SvetochHandler)


class SvetochHandler(SimpleHTTPRequestHandler):
    """HTTP request handler serving Svetoch phone, admin, and student views."""

    server: SvetochHTTPServer  # type: ignore[assignment]

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        server = kwargs.get("server") or (args[2] if len(args) > 2 else None)
        directory = str(server.app_dir) if server is not None else str(get_app_dir())
        super().__init__(*args, directory=directory, **kwargs)

    def _log(self, message: str) -> None:
        if not self.server.quiet:
            print(message)

    def do_GET(self) -> None:  # noqa: N802
        try:
            parsed = urlparse(self.path)
            path = parsed.path
            app_dir = self.server.app_dir

            if path in ("/", "/index.html"):
                self._serve_bytes_file(app_dir / "index.html", "text/html; charset=utf-8")
            elif path in ("/admin", "/admin/"):
                self._serve_bytes_file(app_dir / "admin.html", "text/html; charset=utf-8")
            elif path in ("/student", "/student/"):
                self._serve_bytes_file(app_dir / "student.html", "text/html; charset=utf-8")
            elif path.startswith("/stages/") and path.endswith(".js"):
                target = _resolve_stage_subpath(app_dir, path)
                if target is None or not target.is_file():
                    self.send_error(404)
                else:
                    self._serve_bytes_file(
                        target,
                        "application/javascript; charset=utf-8",
                        cors=True,
                    )
            elif path.startswith("/stages/") and path.endswith(".json"):
                target = _resolve_stage_subpath(app_dir, path)
                if target is None or not target.is_file():
                    self.send_error(404)
                else:
                    self._serve_bytes_file(target, "application/json; charset=utf-8", cors=True)
            elif path == "/api/health":
                sections = discover_stages(app_dir)
                from . import __version__

                self._json_response(
                    {
                        "ok": True,
                        "version": __version__,
                        "stages": count_stages(sections),
                        "sections": len(sections),
                    }
                )
            elif path == "/api/stages":
                sections = discover_stages(app_dir)
                self._json_response({"sections": sections})
            elif path == "/api/set_lang":
                qs = parse_qs(parsed.query)
                lang = qs.get("lang", ["ru"])[0]
                with self.server.lock:
                    self.server.state["default_lang"] = lang
                self._json_response({"ok": True, "lang": lang})
                self._log(f"Default language set to: {lang.upper()}")
            elif path == "/api/state":
                with self.server.lock:
                    snapshot = dict(self.server.state)
                    snapshot["logs"] = list(self.server.state["logs"])
                    snapshot["stage_results"] = dict(self.server.state["stage_results"])
                self._json_response(snapshot)
            elif path == "/api/start":
                qs = parse_qs(parsed.query)
                stages = qs.get("stages", [""])[0]
                with self.server.lock:
                    self.server.state["logs"] = []
                    self.server.state["results"] = None
                    self.server.state["stage_results"] = {}
                    self.server.state["stage"] = ""
                    self.server.state["progress"] = 0
                    self.server.state["pending_cmd"] = "start"
                    self.server.state["pending_stages"] = stages
                    self.server.state["running"] = True
                    self.server.state["last_update"] = None
                self._json_response({"ok": True, "cmd": "start", "stages": stages})
                self._log(f"Admin -> START (stages: {stages[:50] if stages else 'all'})")
            elif path == "/api/stop":
                with self.server.lock:
                    self.server.state["pending_cmd"] = "stop"
                    self.server.state["running"] = False
                self._json_response({"ok": True, "cmd": "stop"})
                self._log("Admin -> STOP")
            elif path == "/api/phone/poll":
                with self.server.lock:
                    cmd = self.server.state["pending_cmd"]
                    stages = self.server.state.get("pending_stages", "")
                    default_lang = self.server.state.get("default_lang", "ru")
                    self.server.state["pending_cmd"] = None
                    self.server.state["pending_stages"] = ""
                    self.server.state["phone_connected"] = True
                    self.server.state["phone_last_seen"] = datetime.datetime.now().isoformat()
                self._json_response(
                    {"cmd": cmd, "stages": stages, "default_lang": default_lang}
                )
            elif path == "/api/history":
                self.server.logs_dir.mkdir(parents=True, exist_ok=True)
                files = sorted(self.server.logs_dir.glob("nvg_poc_v3_*.json"), reverse=True)
                history = []
                for f in files[:20]:
                    try:
                        data = json.loads(f.read_text(encoding="utf-8"))
                        if isinstance(data, dict):
                            total = sum(1 for k in data if str(k).startswith("stage"))
                        else:
                            total = 0
                        history.append(
                            {
                                "file": f.name,
                                "time": f.stem.replace("nvg_poc_v3_", ""),
                                "stages": total,
                                "size": f.stat().st_size,
                            }
                        )
                    except (OSError, ValueError):
                        history.append({"file": f.name, "error": True})
                self._json_response({"history": history})
            elif path.startswith("/api/download/"):
                fname = path[len("/api/download/") :]
                if (
                    not fname.startswith("nvg_poc_v3_")
                    or not fname.endswith(".json")
                    or "/" in fname
                    or "\\" in fname
                    or ".." in fname
                ):
                    self.send_error(403)
                    return
                fpath = self.server.logs_dir / fname
                if fpath.is_file():
                    data = fpath.read_bytes()
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json; charset=utf-8")
                    self.send_header("Content-Disposition", f'attachment; filename="{fname}"')
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                else:
                    self.send_error(404)
            else:
                super().do_GET()
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_POST(self) -> None:  # noqa: N802
        try:
            length = int(self.headers.get("Content-Length", 0) or 0)
            body = self.rfile.read(length) if length > 0 else b"{}"
            try:
                data = json.loads(body.decode("utf-8"))
            except (UnicodeDecodeError, ValueError):
                data = {}
            if not isinstance(data, dict):
                data = {}

            path = urlparse(self.path).path
            now = datetime.datetime.now().isoformat()

            if path == "/api/phone/log":
                entry = {
                    "t": now,
                    "msg": data.get("msg", ""),
                    "cls": data.get("cls", ""),
                }
                with self.server.lock:
                    self.server.state["logs"].append(entry)
                    if len(self.server.state["logs"]) > 500:
                        self.server.state["logs"] = self.server.state["logs"][-300:]
                    self.server.state["phone_connected"] = True
                    self.server.state["phone_last_seen"] = now
                self._json_response({"ok": True})
            elif path == "/api/phone/stage":
                with self.server.lock:
                    self.server.state["stage"] = data.get("stage", "")
                    self.server.state["progress"] = data.get("progress", 0)
                    self.server.state["running"] = True
                    self.server.state["phone_connected"] = True
                    self.server.state["phone_last_seen"] = now
                self._json_response({"ok": True})
            elif path == "/api/phone/stage_result":
                with self.server.lock:
                    sr = {
                        "stageId": data.get("stageId"),
                        "serialNum": data.get("serialNum"),
                        "name": data.get("name"),
                        "passed": data.get("passed", False),
                        "metric": data.get("metric", ""),
                        "chart": data.get("chart"),
                        "data": data.get("data", {}),
                    }
                    self.server.state["stage_results"][data.get("stageKey", "")] = sr
                    self.server.state["phone_connected"] = True
                    self.server.state["phone_last_seen"] = now
                self._json_response({"ok": True})
            elif path == "/api/phone/pattern":
                with self.server.lock:
                    self.server.state["pattern"] = data.get("pattern", None)
                    self.server.state["phone_connected"] = True
                    self.server.state["phone_last_seen"] = now
                self._json_response({"ok": True})
            elif path == "/api/phone/results":
                with self.server.lock:
                    self.server.state["results"] = data.get("data", data)
                    self.server.state["running"] = False
                    self.server.state["stage"] = "Завершено"
                    self.server.state["progress"] = 100
                    self.server.state["last_update"] = now
                    self.server.state["phone_connected"] = True
                    results_payload = self.server.state["results"]
                ts = datetime.datetime.now().strftime("%Y-%m-%dT%H_%M_%S_%f")[:22]
                self.server.logs_dir.mkdir(parents=True, exist_ok=True)
                fname = self.server.logs_dir / f"nvg_poc_v3_{ts}.json"
                fname.write_text(
                    json.dumps(results_payload, indent=2, ensure_ascii=False),
                    encoding="utf-8",
                )
                self._log(f"Results saved: {fname}")
                self._json_response({"ok": True, "file": fname.name})
            else:
                self.send_error(404)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _json_response(self, data: Any) -> None:
        body = json.dumps(data, default=str, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _serve_bytes_file(self, path: Path, content_type: str, cors: bool = False) -> None:
        if not path.is_file():
            self.send_error(404)
            return
        data = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        if cors:
            self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
        self.send_header("Pragma", "no-cache")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, fmt: str, *args: Any) -> None:
        if self.server.quiet:
            return
        msg = str(args[0]) if args else ""
        if "/api/phone/poll" not in msg and "/api/state" not in msg:
            super().log_message(fmt, *args)


def create_server(
    host: str = "0.0.0.0",
    port: int = 8443,
    app_dir: Path | None = None,
    data_dir: Path | None = None,
    use_https: bool = True,
    default_lang: str = "ru",
    quiet: bool = False,
) -> SvetochHTTPServer:
    """Create and configure a Svetoch HTTP or HTTPS server."""
    resolved_app = Path(app_dir) if app_dir is not None else get_app_dir()
    resolved_data = Path(data_dir) if data_dir is not None else get_default_data_dir()
    resolved_data.mkdir(parents=True, exist_ok=True)

    server = SvetochHTTPServer(
        (host, port),
        app_dir=resolved_app,
        data_dir=resolved_data,
        default_lang=default_lang,
        quiet=quiet,
    )

    if use_https:
        cert_path = resolved_data / "cert.pem"
        key_path = resolved_data / "key.pem"
        generate_cert(cert_path, key_path)
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(str(cert_path), str(key_path))
        server.socket = ctx.wrap_socket(server.socket, server_side=True)

    return server


def run_server(
    host: str = "0.0.0.0",
    port: int = 8443,
    app_dir: Path | None = None,
    data_dir: Path | None = None,
    use_https: bool = True,
    default_lang: str = "ru",
    quiet: bool = False,
) -> None:
    """Start the Svetoch server and block until KeyboardInterrupt."""
    server = create_server(
        host=host,
        port=port,
        app_dir=app_dir,
        data_dir=data_dir,
        use_https=use_https,
        default_lang=default_lang,
        quiet=quiet,
    )
    scheme = "https" if use_https else "http"
    shown_host = _detect_lan_ip() if host in ("0.0.0.0", "") else host
    actual_port = server.server_address[1]

    if not quiet:
        print("\n" + "=" * 54)
        print("  Svetoch — Optical Neural Computer Server")
        print("=" * 54)
        print(f"  Phone:   {scheme}://{shown_host}:{actual_port}/")
        print(f"  Admin:   {scheme}://{shown_host}:{actual_port}/admin")
        print(f"  Student: {scheme}://{shown_host}:{actual_port}/student")
        print(f"  Data:    {server.data_dir}")
        print("=" * 54 + "\n")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        if not quiet:
            print("\nServer stopped.")
    finally:
        server.server_close()
