from flask import Flask
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy

from config import Config

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = "auth.login"


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    login_manager.init_app(app)

    from app.models import User

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    from flask_login import current_user

    @app.context_processor
    def inject_current_user():
        return {"current_user": current_user}

    from app.routes.auth import bp as auth_bp
    from app.routes.main import bp as main_bp
    from app.routes.business import bp as business_bp
    from app.routes.accounts import bp as accounts_bp
    from app.routes.transactions import bp as transactions_bp
    from app.routes.journals import bp as journals_bp
    from app.routes.parties import bp as parties_bp
    from app.routes.invoices import bp as invoices_bp
    from app.routes.bills import bp as bills_bp
    from app.routes.bank import bp as bank_bp
    from app.routes.tax import bp as tax_bp
    from app.routes.reports import bp as reports_bp
    from app.routes.assistant import bp as assistant_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(business_bp)
    app.register_blueprint(accounts_bp)
    app.register_blueprint(transactions_bp)
    app.register_blueprint(journals_bp)
    app.register_blueprint(parties_bp)
    app.register_blueprint(invoices_bp)
    app.register_blueprint(bills_bp)
    app.register_blueprint(bank_bp)
    app.register_blueprint(tax_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(assistant_bp)

    with app.app_context():
        db.create_all()
        from app.seed import seed_defaults

        seed_defaults()

    return app
