from functools import wraps
import smtplib
import bcrypt
from flask import Blueprint, render_template, request, redirect, url_for, flash, abort, current_app
from flask_login import login_user, logout_user, login_required, current_user
from sqlalchemy import select, or_, func
from sqlalchemy.exc import IntegrityError
from .models import db, Asset, AssetType, Vendor, User, Audit
from .validation import STATUSES, KINDS, validate_asset, validate_definition, clean_text
from .notifications import send_email

web = Blueprint('web',__name__)

def role(name):
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(*args,**kwargs):
            if current_user.role != name:
                abort(403)
            return view(*args,**kwargs)
        return wrapped
    return decorator

def audit(asset, action, detail=''):
    db.session.add(Audit(asset_id=asset.id,user_id=current_user.id,action=action,detail=detail))

def notify_submission(asset):
    try:
        send_email(asset.id,asset.tag)
    except (OSError,smtplib.SMTPException):
        current_app.logger.exception('Submission email failed')
        flash('Submission saved, but email could not be sent. The reminder job will still check it.','warning')

@web.route('/login',methods=['GET','POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('web.register'))
    if request.method=='POST':
        user = User.query.filter_by(username=request.form.get('username','').strip()).first()
        password = request.form.get('password','').encode()
        if user and 0<len(password)<=72 and bcrypt.checkpw(password,user.password_hash.encode()):
            login_user(user)
            return redirect(url_for('web.register'))
        flash('Invalid username or password.','danger')
    return render_template('login.html')

@web.post('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('web.login'))

@web.get('/')
@login_required
def register():
    q = request.args.get('q','').strip()
    query = Asset.query.filter_by(workflow='Approved')
    if q:
        # SQLAlchemy binds the input; escape literal wildcard characters.
        query=query.filter(or_(*(column.icontains(q,autoescape=True) for column in [Asset.tag,Asset.serial,Asset.assigned_user])))
    type_id=request.args.get('type',type=int)
    branch=request.args.get('branch','')
    status=request.args.get('status','')
    if type_id: query=query.filter_by(type_id=type_id)
    if branch: query=query.filter_by(branch=branch)
    if status: query=query.filter_by(status=status)
    branches=db.session.scalars(select(Asset.branch).where(Asset.workflow=='Approved').distinct().order_by(Asset.branch)).all()
    return render_template('register.html',assets=query.order_by(Asset.tag).all(),types=AssetType.query.order_by(AssetType.name).all(),
                           statuses=STATUSES,branches=branches)

@web.get('/submissions')
@role('Capturer')
def submissions():
    return render_template('list.html',title='My submissions',assets=Asset.query.filter_by(capturer_id=current_user.id).order_by(Asset.submitted_at.desc()).all())

@web.get('/approvals')
@role('Approver')
def approvals():
    return render_template('list.html',title='Pending my approval',assets=Asset.query.filter_by(approver_id=current_user.id,workflow='Pending Approval').order_by(Asset.submitted_at).all())

@web.get('/assets/<int:asset_id>')
@login_required
def detail(asset_id):
    asset=db.get_or_404(Asset,asset_id)
    if asset.workflow!='Approved' and current_user.id not in (asset.capturer_id,asset.approver_id):
        abort(403)
    history=Audit.query.filter_by(asset_id=asset.id).order_by(Audit.created_at,Audit.id).all()
    return render_template('detail.html',asset=asset,history=history)

def form_view(asset=None):
    types=AssetType.query.order_by(AssetType.name).all()
    vendors=Vendor.query.order_by(Vendor.name).all()
    values={}
    if asset:
        for key in ['tag','make','model','serial','branch','assigned_user','status','purchase_date','price','invoice','warranty_expiry','type_id','vendor_id']:
            values[key]=str(getattr(asset,key))
        values.update({'attr_'+k:str(v) for k,v in asset.attributes.items()})
    if request.method=='POST':
        values=request.form.to_dict()
        try:
            type_id=request.form.get('type_id',type=int)
            typ=db.session.get(AssetType,type_id) if type_id else None
            vendor_id=request.form.get('vendor_id',type=int)
            vendor=db.session.get(Vendor,vendor_id) if vendor_id else None
            today=db.session.scalar(select(func.timezone('Africa/Johannesburg',func.now()).cast(db.Date)))
            data=validate_asset(request.form,typ,vendor,today)
            if asset:
                for key,value in data.items():
                    setattr(asset,key,value)
                asset.workflow='Pending Approval'
                asset.submitted_at=func.now()
                asset.cycle+=1
                audit(asset,'Resubmitted')
            else:
                approver=User.query.filter_by(role='Approver').order_by(User.id).first()
                if not approver:
                    raise ValueError('No approver configured.')
                asset=Asset(**data,capturer_id=current_user.id,approver_id=approver.id,workflow='Pending Approval')
                db.session.add(asset)
                db.session.flush()
                audit(asset,'Submitted')
            db.session.commit()
            flash('Asset submitted for approval.','success')
            notify_submission(asset)
            return redirect(url_for('web.detail',asset_id=asset.id))
        except ValueError as exc:
            db.session.rollback()
            flash(str(exc),'danger')
        except IntegrityError:
            db.session.rollback()
            flash('Asset tag or make / serial number is already registered.','danger')
    return render_template('capture.html',title='Edit and resubmit' if asset and asset.id else 'Add asset',
                           types=types,vendors=vendors,values=values,statuses=STATUSES,
                           definitions={str(t.id):t.fields for t in types})

@web.route('/assets/new',methods=['GET','POST'])
@role('Capturer')
def capture():
    return form_view()

@web.route('/assets/<int:asset_id>/edit',methods=['GET','POST'])
@role('Capturer')
def edit(asset_id):
    stmt=select(Asset).where(Asset.id==asset_id)
    if request.method=='POST':
        stmt=stmt.with_for_update()
    asset=db.session.scalar(stmt)
    if asset is None: abort(404)
    if asset.capturer_id!=current_user.id or asset.workflow!='Rejected': abort(403)
    return form_view(asset)

@web.post('/assets/<int:asset_id>/decision')
@role('Approver')
def decision(asset_id):
    asset=db.session.scalar(select(Asset).where(Asset.id==asset_id).with_for_update())
    if not asset: abort(404)
    if asset.approver_id!=current_user.id or asset.capturer_id==current_user.id or asset.workflow!='Pending Approval':
        abort(403)
    action=request.form.get('decision')
    if action not in ('approve','reject'): abort(400)
    reason=request.form.get('reason','').strip()
    if action=='reject' and (not reason or len(reason)>1000):
        flash('Rejection requires a reason of 1–1000 characters.','danger')
        return redirect(url_for('web.detail',asset_id=asset.id))
    asset.workflow='Approved' if action=='approve' else 'Rejected'
    audit(asset,asset.workflow,reason if action=='reject' else '')
    db.session.commit()
    flash('Asset '+asset.workflow.lower()+'.','success')
    return redirect(url_for('web.detail',asset_id=asset.id))

@web.route('/types',methods=['GET','POST'])
@role('Approver')
def types():
    if request.method=='POST':
        try:
            name,fields=validate_definition(request.form)
            if AssetType.query.filter(func.lower(AssetType.name)==name.lower()).first():
                raise ValueError('This asset type already exists.')
            db.session.add(AssetType(name=name,fields=fields))
            db.session.commit()
            flash('Asset type created. It is available in the capture form.','success')
            return redirect(url_for('web.types'))
        except ValueError as exc:
            db.session.rollback()
            flash(str(exc),'danger')
        except IntegrityError:
            db.session.rollback()
            flash('Asset type already exists.','danger')
    return render_template('types.html',types=AssetType.query.order_by(AssetType.name).all(),kinds=KINDS)

@web.get('/vendors')
@login_required
def vendors():
    return render_template('vendors.html',vendors=Vendor.query.order_by(Vendor.name).all())
