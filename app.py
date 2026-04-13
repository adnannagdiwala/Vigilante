"""
Vigilant — Smart Driver Fatigue Detection & Alert System
Flask application entry point.
"""

from flask import Flask
from flask_socketio import SocketIO
import config


def create_app():
    """Create and configure the Flask application."""
    app = Flask(__name__)
    app.config['SECRET_KEY'] = config.FLASK_SECRET_KEY

    # Initialize SocketIO without eventlet to avoid blocking issues with OpenCV
    socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')

    # Register blueprint
    from dashboard.routes import dashboard_bp, init_app
    app.register_blueprint(dashboard_bp)
    init_app(socketio)

    return app, socketio


app, socketio = create_app()

if __name__ == '__main__':
    print("")
    print("  ====================================================")
    print("  |           VIGILANT                                |")
    print("  |   Smart Driver Fatigue Detection System           |")
    print("  |                                                   |")
    print("  |   Dashboard: http://localhost:5000                 |")
    print("  |   Press Ctrl+C to stop                            |")
    print("  ====================================================")
    socketio.run(
        app,
        host=config.FLASK_HOST,
        port=config.FLASK_PORT,
        debug=config.FLASK_DEBUG,
        allow_unsafe_werkzeug=True,
    )
