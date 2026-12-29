import os
from urllib.parse import urlsplit
import pytest
from dotenv import load_dotenv

load_dotenv()
from flask_migrate import upgrade
from sqlalchemy import text
from app import create_app
from app.models import db
from app.seed import seed

@pytest.fixture(scope='session')
def app():
    uri=os.getenv('TEST_DATABASE_URL')
    if not uri or not urlsplit(uri).path.endswith('_test'):
        pytest.exit('Set TEST_DATABASE_URL to a dedicated PostgreSQL database ending in _test.')
    os.environ['CAPTURER_PASSWORD']='test-capturer-123'
    os.environ['APPROVER_PASSWORD']='test-approver-123'
    app=create_app(dict(TESTING=True,SECRET_KEY='test-only',SQLALCHEMY_DATABASE_URI=uri,WTF_CSRF_ENABLED=False,REMINDER_MINUTES=2))
    with app.app_context():
        upgrade()
    yield app

@pytest.fixture(autouse=True)
def clean_db(app,monkeypatch):
    with app.app_context():
        db.session.execute(text('TRUNCATE reminders, audit, assets, asset_types, vendors, users RESTART IDENTITY CASCADE'))
        db.session.commit()
        seed()
    monkeypatch.setattr('app.web.send_email',lambda *args,**kwargs:None)
    monkeypatch.setattr('app.notifications.send_email',lambda *args,**kwargs:None)

@pytest.fixture
def client(app): return app.test_client()

@pytest.fixture
def login(client):
    def perform(role):
        client.post('/logout')
        return client.post('/login',data={'username':role,'password':f'test-{role}-123'})
    return perform

@pytest.fixture
def laptop(app):
    with app.app_context():
        from app.models import AssetType, Vendor
        typ=AssetType.query.filter_by(name='Laptop / Desktop').one().id
        vendor=Vendor.query.first().id
        today=db.session.scalar(text("SELECT (now() AT TIME ZONE 'Africa/Johannesburg')::date"))
    return dict(type_id=typ,vendor_id=vendor,tag='LAP-001',make='Dell',model='Latitude',serial='SER-001',
        branch='Durban',assigned_user='Test User',status='In use',purchase_date=today.isoformat(),
        warranty_expiry=today.replace(year=today.year+1).isoformat(),price='5000.00',invoice='PO-1',
        attr_cpu='Intel i5',attr_ram='16',attr_disk_type='SSD',attr_disk_capacity='512',
        attr_os='Windows 11',attr_hostname='LAP001')
