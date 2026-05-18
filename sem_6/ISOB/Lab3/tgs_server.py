from cryptography.fernet import Fernet
import json
import time

class TicketGrantingServer:
    def __init__(self, tgs_secret_key):
        self.tgs_secret_key = tgs_secret_key
        self.services = {}

    def register_service(self, service_id, service_key):
        self.services[service_id] = service_key

    def request_service_ticket(self, tgt, authenticator, service_id):
        fernet_tgs = Fernet(self.tgs_secret_key)
        decrypted_tgt = json.loads(fernet_tgs.decrypt(tgt).decode())

        session_key = decrypted_tgt['session_key'].encode()
        client_id = decrypted_tgt['client_id']

        fernet_session = Fernet(session_key)
        decrypted_auth = json.loads(fernet_session.decrypt(authenticator).decode())

        if decrypted_auth['client_id'] != client_id:
            raise Exception("Client ID mismatch")

        if time.time() - decrypted_auth['timestamp'] > 30:
            raise Exception("Authenticator expired")

        if service_id not in self.services:
            raise Exception("Service not registered")

        service_key = self.services[service_id]
        service_session_key = Fernet.generate_key()

        ticket_data = {
            'client_id': client_id,
            'service_session_key': service_session_key.decode(),
            'timestamp': int(time.time()),
            'lifetime': 3600
        }

        fernet_service = Fernet(service_key)
        service_ticket = fernet_service.encrypt(json.dumps(ticket_data).encode())

        response_data = {
            'service_session_key': service_session_key.decode(),
            'service_ticket': service_ticket.decode()
        }

        return fernet_session.encrypt(json.dumps(response_data).encode())
