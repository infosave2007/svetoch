import json
import threading
import urllib.error
import urllib.request

from svetoch.server import create_server


def _http_get(url: str) -> tuple[int, bytes, str]:
    with urllib.request.urlopen(url, timeout=5) as resp:
        return resp.status, resp.read(), resp.headers.get("Content-Type", "")


def _http_post_json(url: str, payload: dict) -> dict:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=5) as resp:
        return json.loads(resp.read().decode("utf-8"))


def test_server_endpoints_and_isolated_data_dir(tmp_path):
    srv = create_server(
        host="127.0.0.1",
        port=0,
        data_dir=tmp_path,
        use_https=False,
        default_lang="en",
        quiet=True,
    )
    port = srv.server_address[1]
    base = f"http://127.0.0.1:{port}"
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()

    try:
        for route in ("/", "/admin", "/student"):
            status, body, ctype = _http_get(f"{base}{route}")
            assert status == 200
            assert "text/html" in ctype
            assert len(body) > 500

        status, body, _ = _http_get(f"{base}/api/health")
        assert status == 200
        health = json.loads(body.decode("utf-8"))
        assert health["ok"] is True
        assert health["stages"] >= 101

        _, body, _ = _http_get(f"{base}/api/stages")
        stages_payload = json.loads(body.decode("utf-8"))
        assert len(stages_payload["sections"]) == 4
        first_js_path = stages_payload["sections"][0]["stages"][0]["js_path"]

        status, js_bytes, js_ctype = _http_get(f"{base}{first_js_path}")
        assert status == 200
        assert "javascript" in js_ctype
        assert len(js_bytes) > 50

        _, start_body, _ = _http_get(f"{base}/api/start?stages=1,2")
        assert json.loads(start_body.decode("utf-8"))["cmd"] == "start"

        _, poll_body, _ = _http_get(f"{base}/api/phone/poll")
        poll_json = json.loads(poll_body.decode("utf-8"))
        assert poll_json["cmd"] == "start"
        assert poll_json["stages"] == "1,2"
        assert poll_json["default_lang"] == "en"

        res = _http_post_json(
            f"{base}/api/phone/results",
            {"data": {"stage1": {"passed": True, "metric": "ok"}}},
        )
        assert res["ok"] is True
        saved_file = tmp_path / "logs" / res["file"]
        assert saved_file.is_file()

        _, hist_body, _ = _http_get(f"{base}/api/history")
        history = json.loads(hist_body.decode("utf-8"))["history"]
        assert any(item["file"] == res["file"] and item["stages"] == 1 for item in history)

        _, dl_body, _ = _http_get(f"{base}/api/download/{res['file']}")
        assert json.loads(dl_body.decode("utf-8"))["stage1"]["passed"] is True

        # Path traversal must be rejected
        for bad_path in ("/api/download/../../etc/passwd", "/stages/../../server.py.js"):
            try:
                _http_get(f"{base}{bad_path}")
                raise AssertionError(f"Expected error for {bad_path}")
            except urllib.error.HTTPError as err:
                assert err.code in (403, 404)
    finally:
        srv.shutdown()
        srv.server_close()
        thread.join(timeout=2)
