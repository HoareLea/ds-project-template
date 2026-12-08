"""Exercise the shared helper and both apps using real SDKs and a local receiver."""

import asyncio
import atexit
import gzip
import importlib
import json
import logging
import os
import socket
import subprocess
import sys
import threading
import time
import zlib
from collections import Counter
from contextlib import asynccontextmanager, contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch
from uuid import UUID


def check_helper(module):
    for missing in ("POSTHOG_PROJECT_TOKEN", "POSTHOG_HOST"):
        with patch.dict(os.environ, {missing: ""}), patch.dict(
            sys.modules, {"posthog": None}
        ):
            disabled = module.Analytics("disabled", "Disabled")
            disabled.track("app_opened")
            assert disabled._client is None

    helper = module.Analytics("helper", "Helper")
    helper._client = client = Mock()
    helper._started = True
    helper.track("unapproved_event")
    client.capture.assert_not_called()
    helper.track(
        "calculation_completed",
        analysis_type="unapproved_label",
        duration_ms=float("nan"),
        email="DO_NOT_TRACK_EMAIL",
        payload="DO_NOT_TRACK_BODY",
        surface="unapproved",
    )
    filtered = client.capture.call_args.kwargs["properties"]
    assert set(filtered) == {"app", "app_id", "$process_person_profile"}
    client.capture.side_effect = RuntimeError("DO_NOT_LOG_EXCEPTION_DETAILS")
    helper.track("app_opened")
    assert helper._before_send({"event": "unapproved_event"}) is None
    filtered = helper._before_send(
        {"event": "app_opened", "properties": {"$os": "runtime", "email": "private"}}
    )["properties"]
    assert set(filtered) == {
        "app",
        "app_id",
        "$process_person_profile",
        "$geoip_disable",
    }

    release = threading.Event()
    blocked_client = Mock()
    blocked_client.shutdown.side_effect = lambda: release.wait(2)
    helper = module.Analytics("blocked", "Blocked")
    with patch("posthog.Posthog", return_value=blocked_client):
        helper.start()
    try:
        with patch.object(module, "SHUTDOWN_SECONDS", 0.05):
            started = time.monotonic()
            helper.shutdown()
            assert time.monotonic() - started < 1, "Sync shutdown was unbounded"
    finally:
        release.set()
    blocked_client.shutdown.assert_called_once_with()

    async def check_async_shutdown():
        helper._native_async = True
        helper._client = client = Mock()

        async def stuck():
            await asyncio.sleep(2)

        client.shutdown = AsyncMock(side_effect=stuck)
        with patch.object(module, "SHUTDOWN_SECONDS", 0.05):
            started = time.monotonic()
            await helper.ashutdown()
            assert time.monotonic() - started < 1, "Async shutdown was unbounded"
        client.shutdown.assert_awaited_once()

    asyncio.run(check_async_shutdown())


def queue_event_for_process_exit():
    from examples.posthog.product_analytics import Analytics

    helper = Analytics("exit-check", "Exit check")
    helper.track("app_opened")
    # Run first at exit, enforcing the documented restriction on every Python build.
    atexit.register(
        patch.object(
            threading.Thread, "start", side_effect=RuntimeError("late thread start")
        ).start
    )


def main():
    project = Path(sys.argv[1]).resolve()
    sys.path.insert(0, str(project))
    import posthog
    import requests as http
    import uvicorn
    from fastapi import FastAPI
    from streamlit.testing.v1 import AppTest

    module = importlib.import_module("examples.posthog.product_analytics")
    requests = []
    delivery_errors = []
    sync_clients, async_clients = [], []
    response_status = {"value": 200}

    class Receiver(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            body = self.rfile.read(int(self.headers["Content-Length"]))
            encoding = self.headers.get("Content-Encoding")
            if encoding == "gzip":
                body = gzip.decompress(body)
            elif encoding == "deflate":
                body = zlib.decompress(body)
            requests.append({"path": self.path, "payload": json.loads(body)})
            response = b'{"status": 1}'
            self.send_response(response_status["value"])
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(response)))
            self.end_headers()
            self.wfile.write(response)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Receiver)
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()
    settings = {
        "POSTHOG_PROJECT_TOKEN": "phc_local_test_project",
        "POSTHOG_HOST": f"http://127.0.0.1:{server.server_port}",
        "POSTHOG_CAPTURE_MODE": "v0",
    }

    def sdk_factory(original, registry):
        def create(*args, **kwargs):
            client = original(
                *args,
                **kwargs,
                on_error=lambda error, events: delivery_errors.append(
                    type(error).__name__
                ),
            )
            registry.append(client)
            return client

        return create

    def events(app_id=None):
        captured = [
            event for request in requests for event in request["payload"]["batch"]
        ]
        if app_id is not None:
            captured = [
                event for event in captured if event["properties"]["app_id"] == app_id
            ]
        return captured

    @contextmanager
    def running_api(application):
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            port = listener.getsockname()[1]
            instance = uvicorn.Server(uvicorn.Config(application, log_level="critical"))
            thread = threading.Thread(
                target=instance.run, kwargs={"sockets": [listener]}, daemon=True
            )
            thread.start()
            try:
                deadline = time.monotonic() + 10
                while not instance.started:
                    assert thread.is_alive() and time.monotonic() < deadline, (
                        "API startup failed"
                    )
                    time.sleep(0.01)
                yield f"http://127.0.0.1:{port}"
            finally:
                instance.should_exit = True
                thread.join(timeout=10)
                assert not thread.is_alive(), "API shutdown did not finish"

    try:
        with patch.dict(os.environ, settings):
            check_helper(module)
            child = subprocess.run(
                [sys.executable, __file__, str(project), "--exit-event"],
                cwd=project,
                capture_output=True,
                text=True,
                timeout=15,
                check=True,
            )
            assert "Traceback" not in child.stderr, child.stderr
            assert [event["event"] for event in events("exit-check")] == ["app_opened"]
            requests.clear()
        with patch.dict(os.environ, settings), patch.object(
            posthog, "Posthog", side_effect=sdk_factory(posthog.Posthog, sync_clients)
        ), patch.object(
            posthog,
            "AsyncPosthog",
            side_effect=sdk_factory(posthog.AsyncPosthog, async_clients),
        ):
            api = importlib.import_module("examples.posthog.api")
            api_id = project.name + "-api"
            with running_api(api.app) as url:
                schema = http.get(f"{url}/openapi.json", timeout=5)
                schema.raise_for_status()
                assert schema.json()["info"]["title"] == api.app.title
                for path in ("health", "docs", "DO_NOT_TRACK_PATH"):
                    http.get(f"{url}/{path}", timeout=5)
                for values in ([1, 2, 3], [987654321.25]):
                    result = http.post(
                        f"{url}/calculate?secret=DO_NOT_TRACK_QUERY",
                        json={"values": values},
                        headers={
                            "X-Analytics-Id": "DO_NOT_TRACK_HEADER",
                            "Authorization": "Bearer DO_NOT_TRACK_TOKEN",
                        },
                        timeout=5,
                    )
                    assert result.status_code == 200
                    assert result.json() == {"total": sum(values)}
                for values in ([], [1e308, 1e308]):
                    assert (
                        http.post(
                            f"{url}/calculate", json={"values": values}, timeout=5
                        ).status_code
                        == 422
                    )
            api_events = events(api_id)
            assert Counter(e["properties"]["status_code"] for e in api_events) == {
                200: 2,
                422: 2,
            }
            assert all(e["event"] == "api_request" for e in api_events)
            assert all(e["properties"]["endpoint"] == "/calculate" for e in api_events)
            assert all(e["properties"]["http_method"] == "POST" for e in api_events)
            assert len({e["distinct_id"] for e in api_events}) == 4
            assert len(async_clients) == 1 and not sync_clients

            lifecycle = []

            @asynccontextmanager
            async def existing_lifespan(application):
                lifecycle.append("started")
                yield {"model": "ready"}
                lifecycle.append("stopped")

            lifecycle_app = FastAPI(lifespan=existing_lifespan)

            @lifecycle_app.get("/items/{item_id}")
            def item(item_id: str):
                return {"item": item_id}

            @lifecycle_app.get("/fail")
            def fail():
                raise RuntimeError("DO_NOT_TRACK_EXCEPTION")

            module.instrument_fastapi(
                lifecycle_app,
                "lifecycle-api",
                "Lifecycle API",
                {"/items/{item_id}", "/fail"},
            )
            with running_api(lifecycle_app) as url:
                assert lifecycle == ["started"]
                assert (
                    http.get(f"{url}/items/DO_NOT_TRACK_ITEM", timeout=5).status_code
                    == 200
                )
                assert http.get(f"{url}/fail", timeout=5).status_code == 500
            assert lifecycle == ["started", "stopped"]
            assert {
                (e["properties"]["endpoint"], e["properties"]["status_code"])
                for e in events("lifecycle-api")
            } == {("/items/{item_id}", 200), ("/fail", 500)}

            app_path = project / "examples/posthog/streamlit_app.py"
            streamlit_id = project.name + "-streamlit"
            key = "_product_analytics_" + streamlit_id
            first = AppTest.from_file(str(app_path)).run()
            assert not first.exception
            first_id = first.session_state[key]["id"]
            first.run()
            first.button[0].click().run()
            assert not first.exception and first.metric[0].value == "6.0"
            # Logging out clears business state, preserving anonymous analytics state.
            first.session_state["business_state"] = "DO_NOT_TRACK_BUSINESS"
            del first.session_state["business_state"]
            first.run()
            assert first.session_state[key]["id"] == first_id
            second = AppTest.from_file(str(app_path)).run()
            second_id = second.session_state[key]["id"]
            assert second_id != first_id
            second.button[0].click().run()
            assert not second.exception
            assert len(sync_clients) == 1
            sync_clients[0].flush(timeout_seconds=5)
            streamlit_events = events(streamlit_id)
            assert len(streamlit_events) == 6
            for session in (first_id, second_id):
                assert Counter(
                    e["event"] for e in streamlit_events if e["distinct_id"] == session
                ) == {
                    "app_opened": 1,
                    "analysis_started": 1,
                    "calculation_completed": 1,
                }
                assert all(
                    e["properties"]["session_id"] == session
                    for e in streamlit_events
                    if e["distinct_id"] == session
                )
            assert all(
                e["properties"]["analysis_type"] == "template"
                for e in streamlit_events
                if e["event"] != "app_opened"
            )
            assert not delivery_errors, delivery_errors

            app_titles = {
                api_id: api.app.title,
                streamlit_id: first.title[0].value,
                "lifecycle-api": "Lifecycle API",
            }
            allowed = {
                "app",
                "app_id",
                "session_id",
                "analysis_type",
                "endpoint",
                "http_method",
                "status_code",
                "duration_ms",
                "$process_person_profile",
                "$geoip_disable",
            }
            for event in events():
                UUID(event["distinct_id"])
                props = event["properties"]
                assert props["app"] == app_titles[props["app_id"]]
                assert props["$process_person_profile"] is False
                assert props["$geoip_disable"] is True
                assert set(props) <= allowed, props
                assert "duration_ms" not in props or props["duration_ms"] >= 0
            assert all(request["path"] == "/batch/" for request in requests)
            serialized = json.dumps(requests)
            assert "DO_NOT_TRACK" not in serialized and "987654321.25" not in serialized

            module.get_analytics(streamlit_id, app_titles[streamlit_id]).shutdown()
            # Each reload below represents a fresh API worker process.
            module.get_analytics.cache_clear()
            response_status["value"] = 503
            api = importlib.reload(api)
            with running_api(api.app) as url:
                result = http.post(
                    f"{url}/calculate", json={"values": [1, 2]}, timeout=5
                )
                assert result.status_code == 200 and result.json() == {"total": 3}
            assert delivery_errors, "The receiver outage did not reach the real SDK"

            module.get_analytics.cache_clear()
            before_disabled = len(async_clients)
            with patch.dict(os.environ, {"POSTHOG_PROJECT_TOKEN": ""}):
                api = importlib.reload(api)
                with running_api(api.app) as url:
                    assert http.post(
                        f"{url}/calculate", json={"values": [1, 2]}, timeout=5
                    ).json() == {"total": 3}
            assert len(async_clients) == before_disabled
            print(
                "Shared helper, real sync/async SDK delivery, FastAPI lifespan/status/routes, "
                "Streamlit sessions/reruns, privacy, bounded shutdown and outage checks passed."
            )
    finally:
        for client in sync_clients:
            client.shutdown()
        module.get_analytics.cache_clear()
        server.shutdown()
        server.server_close()
        worker.join(timeout=2)


if __name__ == "__main__":
    logging.getLogger(
        "streamlit.runtime.scriptrunner_utils.script_run_context"
    ).setLevel(logging.ERROR)
    if sys.argv[2:] == ["--exit-event"]:
        sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
        queue_event_for_process_exit()
    else:
        main()
