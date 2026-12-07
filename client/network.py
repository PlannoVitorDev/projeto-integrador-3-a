import socket
from pathlib import Path
from typing import Any

from config import ACCESS_TOKEN, HOST, PORT, SERVER_CERT, SOCKET_TIMEOUT
from security_utils import create_client_ssl_context, recv_json, send_json


class ConsultationClient:
    def __init__(
        self,
        host: str = HOST,
        port: int = PORT,
        ca_cert_path: Path = SERVER_CERT,
        access_token: str = ACCESS_TOKEN,
        timeout: float = SOCKET_TIMEOUT,
    ) -> None:
        self._host = host
        self._port = port
        self._ca_cert_path = ca_cert_path
        self._access_token = access_token
        self._timeout = timeout

    def request(self, action: str, **params: Any) -> dict[str, Any]:
        if not self._ca_cert_path.exists():
            raise FileNotFoundError(
                f"Certificado confiavel nao encontrado em {self._ca_cert_path}."
            )
        ssl_context = create_client_ssl_context(self._ca_cert_path)
        payload: dict[str, Any] = {
            "token": self._access_token,
            "acao": action,
            **params,
        }
        with socket.create_connection(
            (self._host, self._port), timeout=self._timeout
        ) as raw_sock:
            raw_sock.settimeout(self._timeout)
            with ssl_context.wrap_socket(
                raw_sock, server_hostname=self._host
            ) as tls_sock:
                send_json(tls_sock, payload)
                return recv_json(tls_sock)
