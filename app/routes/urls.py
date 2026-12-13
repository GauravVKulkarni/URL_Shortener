from flask import Blueprint, current_app, jsonify, render_template, redirect, request
from app.services.shortener import (
    InvalidURLError,
    ShortCodeGenerationError,
    URLNotFoundOrExpiredError,
    create_short_url,
    resolve_short_url,
)

urls_bp = Blueprint("urls", __name__)

@urls_bp.route("/", methods=["GET"])
def index():
    """Serve the simple HTML UI for interacting with the URL shortener."""
    return render_template("index.html")


@urls_bp.route("/api/shorten", methods=["POST"])
def shorten_url():
    """Create a new shortened URL.
    ---
    tags:
      - URLs
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required:
            - long_url
          properties:
            long_url:
              type: string
              example: "https://www.postgresql.org/docs/16/index.html"
            expires_in_hours:
              type: integer
              example: 24
              description: Optional custom TTL in hours (defaults to server config)
    responses:
      201:
        description: Short URL created successfully
      400:
        description: Missing or invalid URL payload
      500:
        description: Failed to allocate a unique short code
    """
    # `silent=True` returns None instead of raising a 400 HTML error if body isn't valid JSON
    payload = request.get_json(silent=True)
    if not payload or "long_url" not in payload:
        return jsonify({"error": "Request JSON must include 'long_url'."}), 400

    long_url = payload["long_url"]
    expires_in_hours = payload.get("expires_in_hours")

    try:
        url_record = create_short_url(
            long_url=long_url,
            expires_in_hours=expires_in_hours,
        )
    except InvalidURLError as exc:
        return jsonify({"error": str(exc)}), 400
    except ShortCodeGenerationError as exc:
        return jsonify({"error": str(exc)}), 500

    base_url = current_app.config["BASE_URL"]
    short_url = f"{base_url}/{url_record.short_code}"

    # Return 201 Created with Location header per REST conventions
    response = jsonify({
        "short_code": url_record.short_code,
        "short_url": short_url,
        "long_url": url_record.long_url,
        "created_at": url_record.created_at.isoformat(),
        "expires_at": url_record.expires_at.isoformat() if url_record.expires_at else None,
    })
    response.status_code = 201
    response.headers["Location"] = short_url
    return response


@urls_bp.route("/<string:short_code>", methods=["GET"])
def redirect_to_long_url(short_code: str):
    """Redirect a short code to its original long URL (HTTP 302).
    ---
    tags:
      - URLs
    parameters:
      - name: short_code
        in: path
        type: string
        required: true
        example: "a8X9kP"
    responses:
      302:
        description: Redirects client to the destination long URL
      404:
        description: Short URL does not exist or has expired
    """
    try:
        long_url = resolve_short_url(short_code)
    except URLNotFoundOrExpiredError as exc:
        return jsonify({"error": str(exc)}), 404

    # HTTP 302 (Temporary Redirect) ensures browsers do not permanently cache the
    # redirect, preserving expiration checks and future click analytics.
    return redirect(long_url, code=302)
