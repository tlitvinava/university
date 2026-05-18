import base64
import hashlib

def generate_key_from_password(password):
    digest = hashlib.sha256(password.encode()).digest()
    return base64.urlsafe_b64encode(digest)
