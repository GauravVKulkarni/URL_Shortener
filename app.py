from flasgger import Swagger
from flask import Flask, jsonify
from db import check_db_connection, init_db

app = Flask(__name__)
swagger = Swagger(app)
init_db(app)


@app.route("/")
def home():
    """Root endpoint
    ---
    responses:
      200:
        description: Server status message
    """
    return jsonify({"message": "URL Shortener API is running!"})


@app.route("/health")
def health():
    """Health check including PostgreSQL connection status
    ---
    responses:
      200:
        description: App and database are healthy
      503:
        description: Database connection failed
    """
    db_ok, error = check_db_connection()
    return jsonify({
        "status": "ok" if db_ok else "degraded",
        "postgres": db_ok,
        "error": error,
    }), (200 if db_ok else 503)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
