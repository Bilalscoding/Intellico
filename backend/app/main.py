import os
# Set PyTorch CUDA memory allocator config BEFORE importing torch
# This must be done before any PyTorch imports
os.environ.setdefault('PYTORCH_CUDA_ALLOC_CONF', 'expandable_segments:True')

from flask import Flask, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
from pathlib import Path

# Load .env file before creating Flask app
env_path = Path(__file__).parent.parent.parent / '.env'
if env_path.exists():
    load_dotenv(env_path)
else:
    # Also try loading from backend directory
    load_dotenv(Path(__file__).parent.parent / '.env')

app = Flask(__name__)
CORS(app)

# Load config from environment variables (now includes .env file)
app.config.from_prefixed_env()

from .controllers import register_routes
register_routes(app)

@app.route("/health")
def health():
    """Health check endpoint with model status"""
    from .config import Config
    from .controllers import paper_analyzer
    config = Config()
    
    # Check if model is loaded
    local_loaded = False
    try:
        if hasattr(paper_analyzer, 'model_router') and paper_analyzer.model_router:
            local_loaded = bool(getattr(paper_analyzer.model_router, 'local_loaded', False))
    except Exception:
        pass

    mongodb_status = "unavailable"
    try:
        from pymongo import MongoClient
        client = MongoClient(config.MONGO_URI, serverSelectionTimeoutMS=1000)
        client.admin.command("ping")
        mongodb_status = "ok"
        client.close()
    except Exception:
        mongodb_status = "unavailable"
    
    health_status = {
        "status": "ok",
        "server": "running",
        "mongodb": {
            "status": mongodb_status
        },
        "model": {
            "backend": config.MODEL_BACKEND,
            "local_loaded": local_loaded,
            "remote_url_configured": bool(config.MODEL_API_URL),
            "api_format": config.MODEL_API_FORMAT,
            "timeout_seconds": config.MODEL_TIMEOUT_SECONDS
        }
    }
    
    return jsonify(health_status), 200

if __name__ == "__main__":
    # Get configuration from environment variables
    port = int(os.getenv("FLASK_PORT", "2750"))
    host = os.getenv("FLASK_HOST", "0.0.0.0")
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    
    from .config import Config
    config = Config()
    
    # Print startup information
    print("\n" + "=" * 60)
    print("Intellico Backend Server")
    print("=" * 60)
    print(f"\nModel Configuration:")
    print(f"  Backend: {config.MODEL_BACKEND}")
    print(f"  Base Model: {config.BASE_MODEL_NAME}")
    if config.ADAPTER_PATH:
        print(f"  Adapter: {config.ADAPTER_PATH}")
        print(f"  HuggingFace Repo: {config.USE_HUGGINGFACE_REPO}")
    else:
        print(f"  Adapter: None (using base model)")
    if config.MODEL_BACKEND == "remote":
        print(f"  Remote API Format: {config.MODEL_API_FORMAT}")
        print(f"  Remote URL Configured: {bool(config.MODEL_API_URL)}")
    print(f"\nServer Configuration:")
    print(f"  Host: {host}")
    print(f"  Port: {port}")
    print(f"  Debug Mode: {debug}")
    print(f"\nMongoDB:")
    print(f"  URI Configured: {bool(config.MONGO_URI)}")
    print(f"\n" + "=" * 60)
    print(f"Starting server on http://{host}:{port}")
    print("=" * 60)
    print("\nAPI Endpoints:")
    print(f"  Health Check: http://{host}:{port}/health")
    print(f"  Upload Paper: http://{host}:{port}/api/upload")
    print(f"  Question Answer: http://{host}:{port}/api/qa/<paper_id>")
    print(f"  Summarize: http://{host}:{port}/api/summarize/<paper_id>")
    print(f"  Flowchart: http://{host}:{port}/api/flowchart/<paper_id>")
    print("\nPress CTRL+C to stop the server\n")
    
    app.run(host=host, port=port, debug=debug)
