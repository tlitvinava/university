from cryptography.fernet import Fernet
import json
import time

class ApplicationServer:
    def __init__(self, service_key):
        self.service_key = service_key

    def verify_ticket(self, service_ticket, authenticator):
        fernet_service = Fernet(self.service_key)
        ticket_data = json.loads(fernet_service.decrypt(service_ticket).decode())

        session_key = ticket_data['service_session_key'].encode()
        client_id = ticket_data['client_id']

        fernet_session = Fernet(session_key)
        auth_data = json.loads(fernet_session.decrypt(authenticator).decode())

        if auth_data['client_id'] != client_id:
            raise Exception("Client ID mismatch")

        if time.time() - auth_data['timestamp'] > 30:
            raise Exception("Authenticator expired")

        return True
