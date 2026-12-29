import os
from datetime import timedelta
from zoneinfo import ZoneInfo
from flask import Flask
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_wtf.csrf import CSRFProtect
from .models import db, User

def create_app(config=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.getenv('SECRET_KEY'),
        SQLALCHEMY_DATABASE_URI=os.getenv('DATABASE_URL'),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SMTP_HOST=os.getenv('SMTP_HOST','localhost'),
        SMTP_PORT=int(os.getenv('SMTP_PORT','1025')),
        SMTP_USER=os.getenv('SMTP_USER',''),
        SMTP_PASSWORD=os.getenv('SMTP_PASSWORD',''),
        SMTP_STARTTLS=os.getenv('SMTP_STARTTLS','false').lower()=='true',
        SMTP_FROM=os.getenv('SMTP_FROM','register@example.test'),
        APPROVER_EMAIL=os.getenv('APPROVER_EMAIL','approver@example.test'),
        BASE_URL=os.getenv('BASE_URL','http://localhost:8000').rstrip('/'),
        REMINDER_MINUTES=int(os.getenv('REMINDER_MINUTES','120')),
        CHECK_SECONDS=int(os.getenv('CHECK_SECONDS','60')),
        SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax',
        SESSION_COOKIE_SECURE=os.getenv('COOKIE_SECURE','false').lower()=='true',
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
        MAX_CONTENT_LENGTH=128*1024,
    )
    if config:
        app.config.update(config)
    if not app.config['SECRET_KEY'] or not app.config['SQLALCHEMY_DATABASE_URI']:
        raise RuntimeError('Set SECRET_KEY and DATABASE_URL in .env')
    if not app.config['SQLALCHEMY_DATABASE_URI'].startswith('postgresql'):
        raise RuntimeError('PostgreSQL is required')
    if min(app.config['REMINDER_MINUTES'],app.config['CHECK_SECONDS']) < 1:
        raise RuntimeError('Reminder interval and check seconds must be positive')
    db.init_app(app)
    Migrate(app, db)
    CSRFProtect(app)
    login = LoginManager(app)
    login.login_view = 'web.login'
    @login.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id)) if user_id.isdigit() else None
    @app.template_filter('localtime')
    def localtime(value):
        return value.astimezone(ZoneInfo('Africa/Johannesburg')).strftime('%d %b %Y, %H:%M:%S SAST')
    from .web import web
    app.register_blueprint(web)
    from .commands import register_commands
    register_commands(app)
    return app
