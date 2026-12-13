from app import create_app

app = create_app()

if __name__ == "__main__":
    # `debug=True` enables auto-reload on file save and interactive tracebacks.
    # Never enable debug=True in production.
    app.run(host="127.0.0.1", port=5000, debug=True)
