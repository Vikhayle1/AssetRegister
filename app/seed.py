import os
import bcrypt
from .models import db, User, Vendor, AssetType

def field(key,label,kind='text',unit='',choices=None,required=True):
    result = dict(key=key,label=label,kind=kind,unit=unit,required=required)
    if choices:
        result['choices']=choices
    return result

TYPES = {
    'Laptop / Desktop': [
        field('cpu','CPU model'),field('ram','RAM','integer','GB'),
        field('disk_type','Disk type','choice',choices=['SSD','HDD']),
        field('disk_capacity','Disk capacity','integer','GB'),
        field('os','Operating system and version'),field('hostname','Hostname')],
    'UPS': [field('va','Capacity','number','VA'),field('kw','Capacity','number','kW'),
            field('input_voltage','Input voltage','number','V'),field('output_voltage','Output voltage','number','V'),
            field('battery_count','Battery count','integer'),field('battery_replacement','Battery replacement date','date')],
    'Monitor': [field('screen_size','Screen size','number','inches'),field('resolution','Resolution'),
                field('panel','Panel type'),field('ports','Ports')],
    'Printer': [field('printer_type','Type','choice',choices=['Laser','Inkjet']),
                field('colour','Colour','boolean'),field('network','Network','boolean'),
                field('ip','IP address','ip',required=False)],
    'Network device': [field('device_type','Device type','choice',choices=['Switch','Router','Firewall','AP']),
                       field('port_count','Port count','integer'),field('management_ip','Management IP','ip'),
                       field('firmware','Firmware version')]
}

def seed():
    for username,role,env in [('capturer','Capturer','CAPTURER_PASSWORD'),('approver','Approver','APPROVER_PASSWORD')]:
        if not User.query.filter_by(username=username).first():
            password = os.environ.get(env)
            if not password or not 8 <= len(password.encode()) <= 72:
                raise ValueError(f'Set {env} to 8–72 bytes before seeding.')
            db.session.add(User(username=username,role=role,
                password_hash=bcrypt.hashpw(password.encode(),bcrypt.gensalt()).decode()))
    for name,contact,phone,email in [
        ('Demo IT Supplies','Alex Mokoena','031 555 0101','sales@itsupplies.example'),
        ('Demo Power Systems','Sam Naidoo','031 555 0102','sales@power.example')]:
        if not Vendor.query.filter_by(name=name).first():
            db.session.add(Vendor(name=name,contact_person=contact,phone=phone,email=email))
    for name,fields in TYPES.items():
        if not AssetType.query.filter_by(name=name).first():
            db.session.add(AssetType(name=name,fields=fields))
    db.session.commit()
