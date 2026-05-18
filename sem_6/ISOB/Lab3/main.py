from cryptography.fernet import Fernet, InvalidToken
from auth_server import AuthenticationServer
from tgs_server import TicketGrantingServer
from app_server import ApplicationServer
from common import generate_key_from_password
import json
import time

def setup():
    tgs_key = Fernet.generate_key()
    ap_key = Fernet.generate_key()

    print(f'TGS KEY: {tgs_key}')
    print(f'APP KEY: {ap_key}')

    as_server = AuthenticationServer(tgs_key)
    tgs_server = TicketGrantingServer(tgs_key)
    ap_server = ApplicationServer(ap_key)

    as_server.register_client("taya", "1234")
    tgs_server.register_service("server", ap_key)
    return as_server, tgs_server, ap_server


if __name__ == "__main__":
    try:
        as_server, tgs_server, ap_server = setup()

        client = type('client', (), {})()
        client.id = "taya"
        client.password = "1234"

        client_key = generate_key_from_password(client.password)
        print(f'Client key: {client_key}')
        tgt_response = as_server.request_tgt(client.id)
        response = Fernet(client_key).decrypt(tgt_response)
        tgt_data = json.loads(response.decode())
        client.session_key = tgt_data['session_key'].encode()
        print(f'Session key: {client.session_key}')
        client.tgt = tgt_data['tgt'].encode()

        authenticator = Fernet(client.session_key).encrypt(
            json.dumps({'client_id': client.id,
                        'timestamp': int(time.time())}).encode()
        )

        service_ticket_response = tgs_server.request_service_ticket(
            client.tgt, authenticator, "server"
        )

        service_data = json.loads(Fernet(client.session_key).decrypt(
            service_ticket_response).decode())
        client.service_session_key = service_data['service_session_key'].encode(
        )
        client.service_ticket = service_data['service_ticket'].encode()

        auth = Fernet(client.service_session_key).encrypt(
            json.dumps({'client_id': client.id,
                        'timestamp': int(time.time())}).encode()
        )

        if ap_server.verify_ticket(client.service_ticket, auth):
            print("Authentication successful")
        else:
            raise Exception("Wrong service ticket")

    except InvalidToken:
        print('Authentication failed: Wrong password')

    except Exception as e:
        print(f'Authentication failed: {e}')
