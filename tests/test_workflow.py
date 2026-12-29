from sqlalchemy import text
from app.models import db, Asset, Audit, Reminder, AssetType
from app.notifications import check_reminders

def submit(client,login,laptop):
    login('capturer')
    response=client.post('/assets/new',data=laptop)
    assert response.status_code==302
    return response.location

def test_approval_and_register(client,login,laptop,app):
    path=submit(client,login,laptop)
    assert b'LAP-001' not in client.get('/').data
    assert b'LAP-001' in client.get('/submissions').data
    assert client.post(path+'/decision',data={'decision':'approve'}).status_code==403
    login('approver')
    assert b'LAP-001' in client.get('/approvals').data
    assert client.post(path+'/decision',data={'decision':'approve'}).status_code==302
    assert b'LAP-001' in client.get('/?q=LAP-001').data
    assert b'LAP-001' not in client.get('/?q=not-found').data
    assert client.post(path+'/decision',data={'decision':'approve'}).status_code==403
    with app.app_context():
        assert [a.action for a in Audit.query.order_by(Audit.id)]==['Submitted','Approved']

def test_rejection_and_resubmission(client,login,laptop,app):
    path=submit(client,login,laptop)
    login('approver')
    client.post(path+'/decision',data={'decision':'reject','reason':''})
    with app.app_context(): assert Asset.query.one().workflow=='Pending Approval'
    client.post(path+'/decision',data={'decision':'reject','reason':'Incorrect RAM'})
    assert b'Incorrect RAM' in client.get(path).data
    login('capturer')
    assert client.get(path+'/edit').status_code==200
    laptop['attr_ram']='8'
    assert client.post(path+'/edit',data=laptop).status_code==302
    with app.app_context():
        a=Asset.query.one()
        assert (a.workflow,a.cycle,a.attributes['ram'])==('Pending Approval',2,8)
        assert [h.action for h in Audit.query.order_by(Audit.id)]==['Submitted','Rejected','Resubmitted']

def test_validation_and_duplicates(client,login,laptop,app):
    login('capturer')
    invalid=dict(laptop,attr_ram='-1')
    assert b'positive whole number' in client.post('/assets/new',data=invalid).data
    assert b'warranty must expire' in client.post('/assets/new',data=dict(laptop,warranty_expiry=laptop['purchase_date'])).data
    assert b'Purchase cannot be in the future' in client.post('/assets/new',data=dict(laptop,purchase_date='2099-01-01')).data
    assert client.post('/assets/new',data=laptop).status_code==302
    assert b'already registered' in client.post('/assets/new',data=dict(laptop,tag='lap-001',serial='NEW')).data
    assert b'already registered' in client.post('/assets/new',data=dict(laptop,tag='NEW',make='dell',serial='ser-001')).data
    with app.app_context(): assert Asset.query.count()==1

def test_reminder_period_and_restart(client,login,laptop,app,monkeypatch):
    path=submit(client,login,laptop)
    emails=[]
    monkeypatch.setattr('app.notifications.send_email',lambda *a,**kw:emails.append((a,kw)))
    with app.app_context():
        assert check_reminders()==0
        db.session.execute(text("UPDATE assets SET submitted_at=now()-interval '121 seconds'"))
        db.session.commit()
        assert check_reminders()==1
        db.session.remove()
        assert check_reminders()==0
        db.session.execute(text("UPDATE assets SET submitted_at=now()-interval '241 seconds'"))
        db.session.commit()
        assert check_reminders()==1
        assert check_reminders()==0
        assert Reminder.query.count()==2
        assert Audit.query.filter_by(action='Reminder sent').count()==2
    login('approver')
    client.post(path+'/decision',data={'decision':'approve'})
    with app.app_context():
        assert check_reminders()==0
    assert len(emails)==2

def test_new_type_without_schema_change(client,login,laptop,app):
    login('capturer')
    assert client.post('/types',data={'name':'Mobile Phone'}).status_code==403
    login('approver')
    assert client.post('/types',data=dict(name='Mobile Phone',label=['Storage','IMEI'],kind=['integer','text'],
        unit=['GB',''],choices=['',''],required=['yes','yes'])).status_code==302
    with app.app_context(): type_id=AssetType.query.filter_by(name='Mobile Phone').one().id
    login('capturer')
    form=dict(laptop,type_id=type_id,attr_storage='128',attr_imei='12345')
    assert client.post('/assets/new',data=form).status_code==302
    with app.app_context(): assert Asset.query.one().attributes=={'storage':128,'imei':'12345'}

def test_reminder_resubmission_new_cycle(client,login,laptop,app):
    path=submit(client,login,laptop)
    with app.app_context():
        db.session.execute(text("UPDATE assets SET submitted_at=now()-interval '121 seconds'"))
        db.session.commit()
        assert check_reminders()==1
    login('approver')
    client.post(path+'/decision',data={'decision':'reject','reason':'Check serial'})
    login('capturer')
    client.post(path+'/edit',data=laptop)
    with app.app_context():
        assert check_reminders()==0
        db.session.execute(text("UPDATE assets SET submitted_at=now()-interval '121 seconds'"))
        db.session.commit()
        assert check_reminders()==1
        assert Reminder.query.count()==2

def test_csrf_and_anonymous(client,app):
    assert client.get('/').status_code==302
    app.config['WTF_CSRF_ENABLED']=True
    try:
        assert client.post('/login',data={'username':'capturer','password':'test-capturer-123'}).status_code==400
    finally: app.config['WTF_CSRF_ENABLED']=False
