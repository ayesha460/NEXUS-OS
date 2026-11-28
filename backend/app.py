"""NEXUS OS 2.0 Flask Application Factory & Entrypoint."""

from __future__ import annotations

import atexit
import os
import sys
from pathlib import Path

from flask import Flask, jsonify, request
from flask_cors import CORS

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.config import Config
from backend.extensions import setup_logging
from backend.models.database import init_db
from backend.routes.analytics_routes import analytics_bp
from backend.routes.auth_routes import auth_bp
from backend.routes.dashboard_routes import dashboard_bp
from backend.routes.deadlock_routes import deadlock_bp
from backend.routes.filesystem_routes import filesystem_bp
from backend.routes.insights_routes import insights_bp
from backend.routes.memory_routes import memory_bp
from backend.routes.monitoring_routes import monitoring_bp
from backend.routes.process_routes import process_bp
from backend.routes.reports_routes import reports_bp
from backend.routes.scheduling_routes import scheduling_bp
from backend.routes.settings_routes import settings_bp
from backend.routes.system_routes import system_bp
from backend.services.filesystem_service import ensure_sandbox_initialized
from backend.services.monitoring_service import MetricsSampler


def create_app(config_object: type[Config] = Config) -> Flask:
    app = Flask(__name__, static_folder=None)
    app.config.from_object(config_object)

    CORS(app, supports_credentials=True)
    logger = setup_logging(Path(app.config["LOG_DIR"]))

    init_db(Path(app.config["DATABASE_PATH"]))
    ensure_sandbox_initialized(Path(app.config["SANDBOX_DIR"]))

    for bp in (
        auth_bp,
        dashboard_bp,
        monitoring_bp,
        process_bp,
        scheduling_bp,
        memory_bp,
        deadlock_bp,
        filesystem_bp,
        analytics_bp,
        insights_bp,
        system_bp,
        reports_bp,
        settings_bp,
    ):
        app.register_blueprint(bp)

    @app.after_request
    def apply_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault(
            "Referrer-Policy", "strict-origin-when-cross-origin"
        )
        return response

    @app.errorhandler(404)
    def handle_404(err):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Endpoint not found.", "code": "NOT_FOUND"}), 404
        return err

    @app.errorhandler(405)
    def handle_405(err):
        if request.path.startswith("/api/"):
            return (
                jsonify({"error": "Method not allowed.", "code": "METHOD_NOT_ALLOWED"}),
                405,
            )
        return err

    @app.errorhandler(500)
    def handle_500(err):
        logger.exception("Unhandled server error: %s", err)
        if request.path.startswith("/api/"):
            return (
                jsonify({"error": "Internal server error.", "code": "SERVER_ERROR"}),
                500,
            )
        return err

    sampler: MetricsSampler | None = None
    should_start_sampler = bool(app.config.get("ENABLE_BACKGROUND_SAMPLER", True))
    is_reloader_parent = (
        app.debug and os.environ.get("WERKZEUG_RUN_MAIN") != "true"
    )
    if should_start_sampler and not is_reloader_parent:
        sampler = MetricsSampler(
            db_path=Path(app.config["DATABASE_PATH"]),
            interval_sec=int(app.config["METRICS_SAMPLE_INTERVAL_SEC"]),
            retention_days=int(app.config["METRICS_RETENTION_DAYS"]),
            cpu_threshold=float(app.config["CPU_ALERT_THRESHOLD"]),
            memory_threshold=float(app.config["MEMORY_ALERT_THRESHOLD"]),
            disk_threshold=float(app.config["DISK_ALERT_THRESHOLD"]),
        )
        sampler.start()
        atexit.register(sampler.stop)
    app.extensions["metrics_sampler"] = sampler

    return app


if __name__ == "__main__":
    app = create_app()
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "5000"))
    debug = os.environ.get("FLASK_DEBUG", "0") == "1"
    print(f"Starting NEXUS OS 2.0 on http://{host}:{port} ...")
    app.run(host=host, port=port, debug=debug)
