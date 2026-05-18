from cryptography.fernet import Fernet
import json
import time
from common import generate_key_from_password

class AuthenticationServer:
    def __init__(self, tgs_secret_key):
        self.clients = {}
        self.tgs_secret_key = tgs_secret_key

    def register_client(self, client_id, password):
        key = generate_key_from_password(password)
        self.clients[client_id] = key

    def request_tgt(self, client_id):
        if client_id not in self.clients:
            raise Exception("Client not registered")

        client_key = self.clients[client_id]
        session_key = Fernet.generate_key()
        timestamp = int(time.time())

        tgt_data = {
            'client_id': client_id,
            'session_key': session_key.decode(),
            'timestamp': timestamp,
            'lifetime': 3600
        }

        fernet_tgs = Fernet(self.tgs_secret_key)
        tgt = fernet_tgs.encrypt(json.dumps(tgt_data).encode())

        response_data = {
            'session_key': session_key.decode(),
            'tgt': tgt.decode(),
            'timestamp': timestamp,
            'lifetime': 3600
        }

        fernet_client = Fernet(client_key)
        return fernet_client.encrypt(json.dumps(response_data).encode())
