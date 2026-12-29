from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import CheckConstraint, UniqueConstraint, Index, func
from sqlalchemy.dialects.postgresql import JSONB

db = SQLAlchemy()

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    __table_args__ = (CheckConstraint("role IN ('Capturer','Approver')", name='ck_user_role'),)

class Vendor(db.Model):
    __tablename__ = 'vendors'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), unique=True, nullable=False)
    contact_person = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(40), nullable=False)
    email = db.Column(db.String(254), nullable=False)

class AssetType(db.Model):
    __tablename__ = 'asset_types'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    # Ordered metadata definitions; validated on creation.
    fields = db.Column(JSONB, nullable=False)

class Asset(db.Model):
    __tablename__ = 'assets'
    id = db.Column(db.Integer, primary_key=True)
    type_id = db.Column(db.ForeignKey('asset_types.id'), nullable=False, index=True)
    vendor_id = db.Column(db.ForeignKey('vendors.id'), nullable=False)
    capturer_id = db.Column(db.ForeignKey('users.id'), nullable=False, index=True)
    approver_id = db.Column(db.ForeignKey('users.id'), nullable=False, index=True)
    tag = db.Column(db.String(80), nullable=False, unique=True)
    make = db.Column(db.String(100), nullable=False)
    model = db.Column(db.String(100), nullable=False)
    serial = db.Column(db.String(120), nullable=False)
    branch = db.Column(db.String(100), nullable=False, index=True)
    assigned_user = db.Column(db.String(120), nullable=False)
    status = db.Column(db.String(20), nullable=False)
    purchase_date = db.Column(db.Date, nullable=False)
    price = db.Column(db.Numeric(14, 2), nullable=False)
    invoice = db.Column(db.String(120), nullable=False)
    warranty_expiry = db.Column(db.Date, nullable=False)
    attributes = db.Column(JSONB, nullable=False)
    workflow = db.Column(db.String(24), nullable=False, default='Pending Approval')
    submitted_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=func.now())
    cycle = db.Column(db.Integer, nullable=False, default=1)
    asset_type = db.relationship(AssetType)
    vendor = db.relationship(Vendor)
    capturer = db.relationship(User, foreign_keys=[capturer_id])
    approver = db.relationship(User, foreign_keys=[approver_id])
    __table_args__ = (
        UniqueConstraint('make', 'serial', name='uq_make_serial'),
        CheckConstraint("status IN ('In use','In stock','Repair','Disposed')", name='ck_asset_status'),
        CheckConstraint("workflow IN ('Pending Approval','Approved','Rejected')", name='ck_asset_workflow'),
        CheckConstraint('price >= 0 AND warranty_expiry > purchase_date', name='ck_asset_purchase'),
        CheckConstraint('capturer_id <> approver_id AND cycle > 0', name='ck_asset_assignment'),
        Index('ix_asset_pending', 'workflow', 'submitted_at'),
        Index('ix_asset_make_serial_ci', func.lower(make), func.lower(serial), unique=True),
        Index('ix_asset_tag_ci', func.lower(tag), unique=True),
    )

class Audit(db.Model):
    __tablename__ = 'audit'
    id = db.Column(db.Integer, primary_key=True)
    asset_id = db.Column(db.ForeignKey('assets.id'), nullable=False, index=True)
    user_id = db.Column(db.ForeignKey('users.id'), nullable=True)
    action = db.Column(db.String(40), nullable=False)
    detail = db.Column(db.Text, nullable=False, default='')
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=func.now())
    user = db.relationship(User)

class Reminder(db.Model):
    __tablename__ = 'reminders'
    id = db.Column(db.Integer, primary_key=True)
    asset_id = db.Column(db.ForeignKey('assets.id'), nullable=False)
    cycle = db.Column(db.Integer, nullable=False)
    period = db.Column(db.Integer, nullable=False)
    state = db.Column(db.String(20), nullable=False, default='claimed')
    claimed_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=func.now())
    __table_args__ = (UniqueConstraint('asset_id','cycle','period', name='uq_reminder_period'),)
