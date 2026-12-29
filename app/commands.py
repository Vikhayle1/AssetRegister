import time
import click
from flask import current_app
from .models import db
from .seed import seed
from .notifications import check_reminders

def register_commands(app):
    @app.cli.command('seed')
    def seed_command():
        seed()
        click.echo('Demo users, vendors and types ready.')

    @app.cli.command('reminders')
    @click.option('--once',is_flag=True,help='Run one check and exit.')
    def reminders(once):
        while True:
            try:
                click.echo(f'Reminders sent: {check_reminders()}')
            except Exception:
                db.session.rollback()
                current_app.logger.exception('Reminder check failed')
                if once:
                    raise
            finally:
                db.session.remove()
            if once:
                break
            time.sleep(current_app.config['CHECK_SECONDS'])
