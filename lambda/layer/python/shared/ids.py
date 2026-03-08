import uuid
from datetime import datetime

def generate_uuid():
    return str(uuid.uuid4())

def get_iso_timestamp():
    return datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
