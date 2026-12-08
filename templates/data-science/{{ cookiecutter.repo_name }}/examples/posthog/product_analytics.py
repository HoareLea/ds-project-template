"""Explicit, anonymous product events using the team's shared event contract.

No SDK is imported or client created without both configuration variables.
Only static operation labels, route templates, timings and generated IDs are sent.
"""

from __future__ import annotations

import asyncio
import atexit
import math
import os
import re
import threading
from contextlib import asynccontextmanager, contextmanager
from functools import lru_cache
from time import perf_counter
from uuid import uuid4

EVENTS = frozenset(
    {
        "app_opened",
        "analysis_started",
        "analysis_completed",
        "calculation_completed",
        "report_generated",
        "download_initiated",
        "validation_completed",
        "submission_completed",
        "job_submitted",
        "api_request",
        "job_started",
        "job_succeeded",
        "job_failed",
    }
)
LABELS = frozenset(
    {
        "backlog",
        "carbon",
        "peak",
        "epc",
        "benchmarking",
        "sector_overview",
        "cluster_information",
        "cluster_analysis",
        "readings_validation",
        "utility_submission",
        "analysis_report",
        "template",
        "schedule",
        "combined_data",
        "simulation",
        "optimisation",
    }
)
SDK_OPTIONS = {
    "disable_geoip": True,
    "max_queue_size": 200,
    "flush_at": 20,
    "flush_interval": 5,
    "timeout": 2,
    "max_retries": 0,
}
SHUTDOWN_SECONDS = 3


def _properties(values):
    """Reject unknown fields rather than attempting to redact arbitrary payloads."""
    result = {}
    for key, value in values.items():
        if key == "duration_ms" and isinstance(value, (int, float)):
            if math.isfinite(value) and value >= 0:
                result[key] = round(value, 2)
        elif key == "status_code" and type(value) is int and 100 <= value <= 599:
            result[key] = value
        elif (
            key == "http_method"
            and isinstance(value, str)
            and value in {"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"}
        ):
            result[key] = value
        elif (
            key in {"analysis_type", "report_type", "download_type"}
            and isinstance(value, str)
            and value in LABELS
        ):
            result[key] = value
        elif key in {"session_id", "execution_id"} and isinstance(value, str):
            if re.fullmatch(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", value):
                result[key] = value
        elif key == "error_type" and isinstance(value, str):
            if re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,63}", value):
                result[key] = value
        elif key == "endpoint" and isinstance(value, str):
            if re.fullmatch(r"/[A-Za-z0-9_/{},:.<>-]*", value):
                result[key] = value
    return result


def _prepare_sync_shutdown(client):
    # Start the worker while the interpreter is running. At exit we can signal
    # it and wait for queued events without creating a thread or blocking forever.
    requested = threading.Event()

    def drain():
        requested.wait()
        try:
            client.shutdown()
        except Exception:
            pass

    worker = threading.Thread(target=drain, daemon=True)
    worker.start()

    def finish():
        requested.set()
        worker.join(timeout=SHUTDOWN_SECONDS)

    return finish


class Analytics:
    def __init__(self, app_id, app):
        self.app_id = app_id
        self.app = app
        self._client = None
        self._started = False
        self._native_async = False
        self._finish_shutdown = None
        self._lock = threading.Lock()

    def _before_send(self, event):
        if event.get("event") not in EVENTS:
            return None
        props = _properties(event.get("properties") or {})
        props.update(app=self.app, app_id=self.app_id)
        props["$process_person_profile"] = False
        props["$geoip_disable"] = True
        event["properties"] = props
        return event

    def start(self, *, asynchronous=False, flush_interval=None):
        with self._lock:
            if self._started:
                return
            self._started = True
            token = os.environ.get("POSTHOG_PROJECT_TOKEN", "").strip()
            host = os.environ.get("POSTHOG_HOST", "").strip()
            if not token or not host:
                return
            try:
                options = dict(SDK_OPTIONS, host=host, before_send=self._before_send)
                if flush_interval is not None:
                    options["flush_interval"] = flush_interval
                if asynchronous:
                    try:
                        from posthog import AsyncPosthog
                    except (
                        ImportError
                    ):  # PostHog 6.x supports the existing Python 3.9 images.
                        pass
                    else:
                        self._client = AsyncPosthog(token, **options)
                        self._native_async = True
                        return
                from posthog import Posthog

                self._client = Posthog(
                    token,
                    enable_exception_autocapture=False,
                    enable_local_evaluation=False,
                    **options,
                )
                self._finish_shutdown = _prepare_sync_shutdown(self._client)
                # Own final cleanup; avoid an additional unbounded SDK exit join on 6.x.
                for name in ("join", "_atexit"):
                    callback = getattr(self._client, name, None)
                    if callback is not None:
                        atexit.unregister(callback)
                atexit.register(self._finish_shutdown)
            except Exception:
                self._client = None

    def track(self, event, *, distinct_id=None, **properties):
        if event not in EVENTS:
            return
        self.start()
        if self._client is None:
            return
        try:
            props = _properties(properties)
            props.update(app=self.app, app_id=self.app_id)
            props["$process_person_profile"] = False
            self._client.capture(
                event, distinct_id=distinct_id or str(uuid4()), properties=props
            )
        except Exception:
            pass

    def shutdown(self):
        with self._lock:
            finish = self._finish_shutdown
            if finish is None:
                return
            self._client = self._finish_shutdown = None
            atexit.unregister(finish)
        finish()

    async def ashutdown(self):
        if not self._native_async:
            await asyncio.to_thread(self.shutdown)
            return
        client, self._client = self._client, None
        if client is not None:
            try:
                await asyncio.wait_for(client.shutdown(), timeout=SHUTDOWN_SECONDS)
            except Exception:
                pass

    @contextmanager
    def job(self):
        # Cached owners may run multiple jobs; each execution owns its SDK client.
        execution = Analytics(self.app_id, self.app)
        # Short jobs must drain before the bounded exit wait, including on SDK 6.x.
        execution.start(flush_interval=0.1)
        execution_id = str(uuid4())
        started = perf_counter()
        execution.track(
            "job_started",
            distinct_id=execution_id,
            execution_id=execution_id,
            duration_ms=0,
        )
        try:
            yield
        except BaseException as error:
            execution.track(
                "job_failed",
                distinct_id=execution_id,
                execution_id=execution_id,
                duration_ms=(perf_counter() - started) * 1000,
                error_type=type(error).__name__,
            )
            raise
        else:
            execution.track(
                "job_succeeded",
                distinct_id=execution_id,
                execution_id=execution_id,
                duration_ms=(perf_counter() - started) * 1000,
            )
        finally:
            execution.shutdown()


@lru_cache(maxsize=8)
def get_analytics(app_id, app):
    return Analytics(app_id, app)


class StreamlitAnalytics:
    def __init__(self, state, app_id, app):
        self.state = state
        self.key = "_product_analytics_" + app_id
        self.analytics = get_analytics(app_id, app)
        session = state.setdefault(self.key, {"id": str(uuid4()), "opened": False})
        self.session_id = session["id"]
        if not session["opened"]:
            session["opened"] = True
            self.track("app_opened")

    def track(self, event, **properties):
        self.analytics.track(
            event, distinct_id=self.session_id, session_id=self.session_id, **properties
        )

    def once(self, key, event, **properties):
        session = self.state[self.key]
        if not session.get(key):
            session[key] = True
            self.track(event, **properties)

    @contextmanager
    def operation(self, analysis_type, completed="calculation_completed"):
        started = perf_counter()
        self.track("analysis_started", analysis_type=analysis_type)
        yield
        self.track(
            completed,
            analysis_type=analysis_type,
            duration_ms=(perf_counter() - started) * 1000,
        )


def instrument_fastapi(app, app_id, title, endpoints):
    """Track only an explicit set of resolved route templates, with no request data."""
    analytics = get_analytics(app_id, title)
    original_lifespan = app.router.lifespan_context

    @asynccontextmanager
    async def lifespan(application):
        analytics.start(asynchronous=True)
        try:
            async with original_lifespan(application) as state:
                yield state
        finally:
            await analytics.ashutdown()

    app.router.lifespan_context = lifespan
    allowed = frozenset(endpoints)

    class Requests:
        def __init__(self, app):
            self.app = app

        async def __call__(self, scope, receive, send):
            if scope["type"] != "http":
                return await self.app(scope, receive, send)
            started, status = perf_counter(), 500

            async def response(message):
                nonlocal status
                if message["type"] == "http.response.start":
                    status = message["status"]
                await send(message)

            try:
                await self.app(scope, receive, response)
            finally:
                route = scope.get("route")
                template = getattr(route, "path", None)
                if template in allowed:
                    analytics.track(
                        "api_request",
                        endpoint=template,
                        http_method=scope.get("method"),
                        status_code=status,
                        duration_ms=(perf_counter() - started) * 1000,
                    )

    app.add_middleware(Requests)
    return analytics


def instrument_flask(app, app_id, title, endpoints):
    from flask import g, request

    analytics = get_analytics(app_id, title)
    allowed = frozenset(endpoints)

    @app.before_request
    def analytics_start():
        g._analytics_start = perf_counter()

    @app.after_request
    def analytics_finish(response):
        template = request.url_rule.rule if request.url_rule else None
        started = getattr(g, "_analytics_start", None)
        if template in allowed and started is not None:
            analytics.track(
                "api_request",
                endpoint=template,
                http_method=request.method,
                status_code=response.status_code,
                duration_ms=(perf_counter() - started) * 1000,
            )
        return response

    return analytics
