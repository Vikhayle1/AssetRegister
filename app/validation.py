"""Server-side validation shared by capture and resubmission."""
import ipaddress
import re
from datetime import date
from decimal import Decimal, InvalidOperation

STATUSES = ['In use','In stock','Repair','Disposed']
KINDS = ['text','integer','number','date','choice','boolean','ip']

def clean_text(value, label, limit=120):
    value = (value or '').strip()
    if not value or len(value) > limit or any(ord(c) < 32 for c in value):
        raise ValueError(f'{label} is required (maximum {limit} characters).')
    return value

def as_date(value, label):
    try:
        return date.fromisoformat(value or '')
    except ValueError:
        raise ValueError(f'{label} must be a valid date.') from None

def decimal_value(value, label, positive=True):
    try:
        number = Decimal(value or '')
        if not number.is_finite() or number > Decimal('999999999999') or (number <= 0 if positive else number < 0):
            raise ValueError
        return number
    except (InvalidOperation, ValueError):
        raise ValueError(f'{label} must be a valid {"positive" if positive else "non-negative"} number.') from None

def validate_fields(form, definitions):
    values = {}
    for field in definitions:
        key, label, kind = field['key'], field['label'], field['kind']
        raw = form.get('attr_' + key, '').strip()
        if not raw:
            if field.get('required'):
                raise ValueError(f'{label} is required.')
            continue
        if kind == 'text':
            value = clean_text(raw, label, 250)
        elif kind == 'integer':
            if not re.fullmatch(r'[0-9]{1,10}', raw) or not 0 < int(raw) <= 2147483647:
                raise ValueError(f'{label} must be a positive whole number.')
            value = int(raw)
        elif kind == 'number':
            value = float(decimal_value(raw, label))
            if value <= 0:
                raise ValueError(f'{label} is too small.')
        elif kind == 'date':
            value = as_date(raw, label).isoformat()
        elif kind == 'choice':
            if raw not in field['choices']:
                raise ValueError(f'{label} is not a valid option.')
            value = raw
        elif kind == 'boolean':
            if raw not in ('Yes','No'):
                raise ValueError(f'{label} must be Yes or No.')
            value = raw
        elif kind == 'ip':
            try:
                value = str(ipaddress.ip_address(raw))
            except ValueError:
                raise ValueError(f'{label} must be a valid IP address.') from None
        else:
            raise ValueError('Unsupported field definition.')
        values[key] = value
    return values

def validate_asset(form, asset_type, vendor, today):
    if not asset_type or not vendor:
        raise ValueError('Choose a valid asset type and vendor.')
    data = {key: clean_text(form.get(key), label, size) for key,label,size in [
        ('tag','Asset tag',80),('make','Make',100),('model','Model',100),
        ('serial','Serial number',120),('branch','Branch',100),
        ('assigned_user','Assigned user',120),('invoice','Invoice / PO number',120)]}
    status = form.get('status')
    if status not in STATUSES:
        raise ValueError('Choose a valid asset status.')
    purchase = as_date(form.get('purchase_date'),'Purchase date')
    warranty = as_date(form.get('warranty_expiry'),'Warranty expiry')
    if purchase > today or warranty <= purchase:
        raise ValueError('Purchase cannot be in the future; warranty must expire after purchase.')
    price = decimal_value(form.get('price'), 'Price', positive=False)
    if price.as_tuple().exponent < -2:
        raise ValueError('Price must have no more than two decimal places.')
    attributes = validate_fields(form, asset_type.fields)
    if asset_type.name == 'Printer' and attributes.get('network') == 'Yes' and not attributes.get('ip'):
        raise ValueError('IP address is required for a network printer.')
    return dict(data, type_id=asset_type.id, vendor_id=vendor.id, status=status,
                purchase_date=purchase, warranty_expiry=warranty, price=price, attributes=attributes)

def validate_definition(form):
    name = clean_text(form.get('name'),'Type name',100)
    labels, kinds = form.getlist('label'), form.getlist('kind')
    units, options, required = form.getlist('unit'), form.getlist('choices'), form.getlist('required')
    if not 1 <= len(labels) <= 30 or len({len(labels),len(kinds),len(units),len(options),len(required)}) != 1:
        raise ValueError('Provide between 1 and 30 complete field definitions.')
    fields = []
    used = set()
    for label,kind,unit,choices,req in zip(labels,kinds,units,options,required):
        label = clean_text(label,'Field label',80)
        key = re.sub(r'[^a-z0-9]+','_',label.lower()).strip('_')
        if not key or key in used or kind not in KINDS or len(unit)>30 or req not in ('yes','no'):
            raise ValueError('Field labels must be distinct and types valid.')
        used.add(key)
        field = dict(key=key,label=label,kind=kind,unit=unit.strip(),required=req=='yes')
        if kind == 'choice':
            vals = [v.strip() for v in choices.split(',') if v.strip()]
            if not 2 <= len(vals) <= 30 or len(set(vals)) != len(vals) or any(len(v)>80 for v in vals):
                raise ValueError('Choice fields need 2–30 distinct comma-separated options.')
            field['choices'] = vals
        fields.append(field)
    return name, fields
