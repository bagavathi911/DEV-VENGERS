import os
import subprocess
from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
from config import Config
from models_db import db, MineZone
from services import ModelService
from routes import api


def _ensure_frontend(app):
    dist = app.config["FRONTEND_DIST"]
    if os.path.isfile(os.path.join(dist, "index.html")):
        return

    frontend = os.path.dirname(dist)
    if not os.path.isfile(os.path.join(frontend, "package.json")):
        raise RuntimeError(f"Frontend files not found at '{frontend}'")

    node_modules = os.path.join(frontend, "node_modules")
    if not os.path.isdir(node_modules):
        subprocess.run(["npm.cmd", "install"], cwd=frontend, shell=True, check=True)

    subprocess.run(["npm.cmd", "run", "build"], cwd=frontend, shell=True, check=True)

    if not os.path.isfile(os.path.join(dist, "index.html")):
        raise RuntimeError(f"Frontend build did not create '{dist}/index.html'")


def create_app(config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if config: app.config.update(config)
    CORS(app, resources={r"/api/*": {"origins": "*"}})
    db.init_app(app)
    app.extensions["ml"] = ModelService(app.config["ARTIFACT_DIR"], app.config["SELECTED_MODEL"],
                                         app.config["RESULTS_DIR"])  # loaded once
    _ensure_frontend(app)
    app.register_blueprint(api)

    @app.get("/")
    def index():
        return send_from_directory(app.config["FRONTEND_DIST"], "index.html")

    @app.get("/<path:path>")
    def frontend(path):
        if path.startswith("api/"):
            return jsonify({"error": "Not found"}), 404
        dist = app.config["FRONTEND_DIST"]
        target = os.path.join(dist, path)
        if os.path.isfile(target):
            return send_from_directory(dist, path)
        if path.startswith("assets/") or os.path.splitext(path)[1]:
            return jsonify({"error": "Not found"}), 404
        return send_from_directory(dist, "index.html")

    with app.app_context():
        db.create_all()
        if app.config["AUTO_SEED"] and MineZone.query.count() == 0:
            if os.path.exists(app.config["DATASET_PATH"]):
                from seed import seed_database
                print("Seeding database:", seed_database(app))

    @app.errorhandler(404)
    def nf(e): return jsonify({"error": "Not found"}), 404

    @app.errorhandler(413)
    def big(e): return jsonify({"error": "File too large (max 10 MB)"}), 413

    @app.errorhandler(Exception)
    def boom(e):
        from werkzeug.exceptions import HTTPException
        if isinstance(e, HTTPException): return jsonify({"error": e.description}), e.code
        app.logger.exception(e); return jsonify({"error": "Internal server error"}), 500
    return app


if __name__ == "__main__":
    create_app().run(host="0.0.0.0", port=5000, debug=False)
