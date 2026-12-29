import smtplib
from email.message import EmailMessage
from flask import current_app
from sqlalchemy import select, func
from sqlalchemy.dialects.postgresql import insert
from .models import db, Asset, Audit, Reminder

def send_email(asset_id, tag, reminder=False):
    cfg = current_app.config
    msg = EmailMessage()
    msg['From'] = cfg['SMTP_FROM']
    msg['To'] = cfg['APPROVER_EMAIL']
    msg['Subject'] = ('Reminder: ' if reminder else 'Approval requested: ') + tag
    msg.set_content(f'Asset {tag} is pending approval.\nReview: {cfg["BASE_URL"]}/assets/{asset_id}\n')
    with smtplib.SMTP(cfg['SMTP_HOST'],cfg['SMTP_PORT'], timeout=10) as smtp:
        if cfg['SMTP_STARTTLS']:
            smtp.starttls()
        if cfg['SMTP_USER']:
            smtp.login(cfg['SMTP_USER'],cfg['SMTP_PASSWORD'])
        smtp.send_message(msg)

def check_reminders():
    """Claim the current elapsed period atomically using PostgreSQL time.

    Claim committed before SMTP: never automatically repeat ambiguous delivery.
    Re-check workflow under row lock before actually sending.
    """
    seconds = current_app.config['REMINDER_MINUTES'] * 60
    elapsed = func.extract('epoch', func.now() - Asset.submitted_at)
    candidates = db.session.execute(select(Asset.id).where(
        Asset.workflow=='Pending Approval', elapsed > seconds)).scalars().all()
    db.session.commit()
    count = 0
    for asset_id in candidates:
        asset = db.session.execute(select(Asset).where(Asset.id==asset_id).with_for_update()).scalar_one_or_none()
        if not asset or asset.workflow != 'Pending Approval':
            db.session.rollback()
            continue
        age = db.session.execute(select(func.extract('epoch',func.now()-asset.submitted_at))).scalar_one()
        period = int(age // seconds)
        if age <= seconds:
            db.session.rollback()
            continue
        claim = db.session.execute(insert(Reminder).values(asset_id=asset.id,cycle=asset.cycle,period=period,state='claimed')
            .on_conflict_do_nothing(index_elements=['asset_id','cycle','period']).returning(Reminder.id)).scalar_one_or_none()
        db.session.commit()
        if claim is None:
            continue
        asset = db.session.execute(select(Asset).where(Asset.id==asset_id).with_for_update()).scalar_one()
        record = db.session.get(Reminder,claim)
        if asset.workflow != 'Pending Approval' or asset.cycle != record.cycle:
            record.state='skipped'
        else:
            try:
                send_email(asset.id,asset.tag,reminder=True)
                record.state='sent'
                db.session.add(Audit(asset_id=asset.id,user_id=None,action='Reminder sent',detail=f'System / period {period}, cycle {asset.cycle}'))
                count += 1
            except (OSError,smtplib.SMTPException):
                record.state='failed'
                db.session.add(Audit(asset_id=asset.id,user_id=None,action='Reminder failed',detail=f'System / period {period}'))
                current_app.logger.exception('SMTP reminder failed for asset %s',asset.id)
        db.session.commit()
    return count
