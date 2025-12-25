from flask import Flask
from controller.database import db
from controller.config import Config
from controller.models import User
import logging
import os

def initialize_app():
    app = Flask(__name__, template_folder='templates', static_folder='static')
    app.config.from_object(Config)

    # Initialize extensions
    db.init_app(app)

    # App context block
    with app.app_context():
        db.create_all()

        # Create default admin if not already exists
        if not User.query.filter_by(email='admin@example.com').first():
            default_admin = User(
                email='admin@example.com',
                password='admin123',  # ⚠️ Hash this in production
                name='Administrator',
                role='admin'
            )
            db.session.add(default_admin)
            db.session.commit()

        # Register blueprints
        from controller.auth_routes import auth_bp
        from controller.routes import main_bp

        app.register_blueprint(auth_bp)
        app.register_blueprint(main_bp)

    return app

# Configure logging
logging.basicConfig(level=logging.INFO)

# Entry point
if __name__ == '__main__':
    app_instance = initialize_app()
    debug_mode = os.getenv("FLASK_DEBUG", "1") == "1"
    app_instance.run(debug=debug_mode)
