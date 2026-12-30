from datetime import date
import os
from pathlib import Path
from flask import Flask, Response, jsonify, request, send_from_directory
from flask_cors import CORS
from sqlalchemy import inspect, text

from app.config import Config
from app.models import db
from app.routes import api
from app.seed import seed_initial_data

FRONTEND_DIST_DIR = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"


def _ensure_schema_columns() -> None:
    """Idempotently add newly introduced columns to pre-existing tables."""
    inspector = inspect(db.engine)
    migrations = {
        "users": {
            "phone": "VARCHAR(30) NULL",
            "role": "VARCHAR(20) NOT NULL DEFAULT 'patient'",
            "status": "VARCHAR(20) NOT NULL DEFAULT 'active'",
            "doctor_id": "INT NULL",
        },
        "doctors": {
            "verification_status": "VARCHAR(20) NOT NULL DEFAULT 'approved'",
        },
        "appointments": {
            "doctor_notes": "TEXT NULL",
        },
    }
    for table, columns in migrations.items():
        if not inspector.has_table(table):
            continue
        existing = {col["name"] for col in inspector.get_columns(table)}
        for col_name, col_def in columns.items():
            if col_name not in existing:
                db.session.execute(text(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_def}"))
    db.session.commit()


def _public_origin() -> str:
    """Determine public site origin respecting reverse-proxy headers (Render/Cloudflare/Nginx)."""
    configured = os.getenv("PUBLIC_SITE_URL", "").strip().rstrip("/")
    if configured:
        return configured
    proto = request.headers.get("X-Forwarded-Proto", request.scheme).split(",")[0].strip()
    host = request.headers.get("X-Forwarded-Host", request.host).split(",")[0].strip()
    return f"{proto}://{host}".rstrip("/")


def _register_seo_and_spa_routes(app: Flask) -> None:
    """Serve dynamic robots.txt/sitemap.xml and built React SPA from frontend/dist."""

    @app.route("/robots.txt", methods=["GET"])
    def robots_txt():
        origin = _public_origin()
        content = (
            "User-agent: *\n"
            "Allow: /\n"
            "Disallow: /api/\n"
            f"Sitemap: {origin}/sitemap.xml\n"
        )
        return Response(content, mimetype="text/plain")

    @app.route("/sitemap.xml", methods=["GET"])
    def sitemap_xml():
        origin = _public_origin()
        lastmod = date.today().isoformat()
        xml = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            "  <url>\n"
            f"    <loc>{origin}/</loc>\n"
            f"    <lastmod>{lastmod}</lastmod>\n"
            "    <changefreq>weekly</changefreq>\n"
            "    <priority>1.0</priority>\n"
            "  </url>\n"
            "</urlset>\n"
        )
        return Response(xml, mimetype="application/xml")

    @app.route("/", defaults={"path": ""})
    @app.route("/<path:path>")
    def serve_frontend(path: str):
        if path == "api" or path.startswith("api/"):
            return jsonify({"error": "API endpoint not found."}), 404

        if not FRONTEND_DIST_DIR.exists():
            return jsonify(
                {
                    "status": "ok",
                    "message": "MediBot API running. Build frontend (npm run build) to serve the web UI here.",
                }
            )

        candidate = FRONTEND_DIST_DIR / path
        if path and candidate.is_file():
            return send_from_directory(FRONTEND_DIST_DIR, path)

        index_file = FRONTEND_DIST_DIR / "index.html"
        if not index_file.is_file():
            return jsonify({"error": "Frontend build index.html not found."}), 404

        origin = _public_origin()
        html_text = index_file.read_text(encoding="utf-8")
        seo_inject = (
            f'    <link rel="canonical" href="{origin}/" />\n'
            f'    <meta property="og:url" content="{origin}/" />\n'
        )
        google_verify = os.getenv("GOOGLE_SITE_VERIFICATION", "").strip()
        if google_verify:
            seo_inject += f'    <meta name="google-site-verification" content="{google_verify}" />\n'
        if "</head>" in html_text:
            html_text = html_text.replace("</head>", f"{seo_inject}  </head>", 1)
        return Response(html_text, mimetype="text/html")


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)

    if test_config:
        app.config.update(test_config)

    CORS(app, resources={r"/api/*": {"origins": "*"}})
    db.init_app(app)
    app.register_blueprint(api)
    _register_seo_and_spa_routes(app)

    with app.app_context():
        db.create_all()
        _ensure_schema_columns()
        if not app.config.get("SKIP_SEED"):
            seed_initial_data()

    return app
