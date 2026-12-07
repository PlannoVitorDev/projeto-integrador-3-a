import logging
import socket
import ssl
import threading
from pathlib import Path
from typing import Any, Callable

from config import (
    ACCESS_TOKEN,
    DATA_FILE,
    HOST,
    PORT,
    SERVER_CERT,
    SERVER_KEY,
    SOCKET_TIMEOUT,
)
from generate_certs import ensure_certificates
from security_utils import (
    create_server_ssl_context,
    recv_json,
    send_json,
    validate_token,
)
from server.repository import InstitutionalRepository

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("hemogo_server")


class RequestProcessor:
    def __init__(self, repository: InstitutionalRepository, expected_token: str) -> None:
        self._repository = repository
        self._expected_token = expected_token
        self._handlers: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {
            "info": self._handle_info,
            "categorias": self._handle_categories,
            "listar": self._handle_list,
            "filtrar": self._handle_filter,
            "buscar": self._handle_search,
            "detalhar": self._handle_detail,
        }

    def process(self, request: dict[str, Any]) -> dict[str, Any]:
        if not validate_token(request.get("token"), self._expected_token):
            return {"status": "erro", "mensagem": "Nao autorizado: token invalido."}

        action = request.get("acao")
        if not isinstance(action, str):
            return {"status": "erro", "mensagem": "Acao nao informada."}

        handler = self._handlers.get(action.strip().lower())
        if handler is None:
            return {"status": "erro", "mensagem": "Acao desconhecida."}

        return handler(request)

    def _handle_info(self, _request: dict[str, Any]) -> dict[str, Any]:
        return {"status": "ok", "data": self._repository.get_institution_info()}

    def _handle_categories(self, _request: dict[str, Any]) -> dict[str, Any]:
        return {"status": "ok", "data": self._repository.list_categories()}

    def _handle_list(self, _request: dict[str, Any]) -> dict[str, Any]:
        return {"status": "ok", "data": self._repository.list_all()}

    def _handle_filter(self, request: dict[str, Any]) -> dict[str, Any]:
        category = self._extract_text(request.get("categoria"), 60)
        if not category:
            return {"status": "erro", "mensagem": "Categoria invalida."}
        return {"status": "ok", "data": self._repository.filter_by_category(category)}

    def _handle_search(self, request: dict[str, Any]) -> dict[str, Any]:
        term = self._extract_text(request.get("termo"), 100)
        if not term:
            return {"status": "erro", "mensagem": "Termo de busca invalido."}
        return {"status": "ok", "data": self._repository.search(term)}

    def _handle_detail(self, request: dict[str, Any]) -> dict[str, Any]:
        record_id = self._extract_text(request.get("id"), 30)
        if not record_id:
            return {"status": "erro", "mensagem": "Identificador invalido."}
        record = self._repository.get_by_id(record_id)
        if record is None:
            return {"status": "erro", "mensagem": "Registro nao encontrado."}
        return {"status": "ok", "data": record}

    @staticmethod
    def _extract_text(value: Any, max_len: int) -> str | None:
        if not isinstance(value, str):
            return None
        cleaned = value.strip()
        if not cleaned or len(cleaned) > max_len:
            return None
        return cleaned


class ConsultationServer:
    def __init__(
        self,
        host: str = HOST,
        port: int = PORT,
        data_path: Path = DATA_FILE,
        cert_path: Path = SERVER_CERT,
        key_path: Path = SERVER_KEY,
        access_token: str = ACCESS_TOKEN,
    ) -> None:
        self._host = host
        self._port = port
        self._cert_path = cert_path
        self._key_path = key_path
        self._repository = InstitutionalRepository(data_path)
        self._processor = RequestProcessor(self._repository, access_token)
        self._ssl_context: ssl.SSLContext | None = None
        self._server_socket: socket.socket | None = None
        self._running = threading.Event()
        self._client_threads: list[threading.Thread] = []

    @property
    def server_address(self) -> tuple[str, int]:
        if self._server_socket is None:
            return (self._host, self._port)
        return self._server_socket.getsockname()

    def start(self) -> None:
        ensure_certificates(self._cert_path, self._key_path, self._cert_path.parent)
        self._ssl_context = create_server_ssl_context(self._cert_path, self._key_path)
        raw_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        raw_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        raw_socket.bind((self._host, self._port))
        raw_socket.listen(16)
        raw_socket.settimeout(1.0)
        self._server_socket = raw_socket
        self._running.set()
        bound_host, bound_port = self.server_address
        logger.info("Servidor TLS iniciado em %s:%s", bound_host, bound_port)

    def serve_forever(self) -> None:
        if self._server_socket is None:
            self.start()
        assert self._server_socket is not None
        while self._running.is_set():
            try:
                client_sock, client_addr = self._server_socket.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            worker = threading.Thread(
                target=self._handle_client,
                args=(client_sock, client_addr),
                daemon=True,
            )
            self._client_threads.append(worker)
            worker.start()

    def stop(self) -> None:
        self._running.clear()
        if self._server_socket is not None:
            try:
                self._server_socket.close()
            except OSError:
                pass
            self._server_socket = None
        for thread in self._client_threads:
            thread.join(timeout=1.0)
        self._client_threads.clear()
        logger.info("Servidor encerrado.")

    def _handle_client(self, raw_sock: socket.socket, client_addr: tuple[str, int]) -> None:
        assert self._ssl_context is not None
        raw_sock.settimeout(SOCKET_TIMEOUT)
        try:
            with self._ssl_context.wrap_socket(raw_sock, server_side=True) as tls_sock:
                request = recv_json(tls_sock)
                action = request.get("acao", "desconhecida")
                response = self._processor.process(request)
                send_json(tls_sock, response)
                logger.info(
                    "Consulta cliente=%s acao=%s status=%s",
                    client_addr[0],
                    action,
                    response.get("status"),
                )
        except ssl.SSLError:
            logger.warning("Conexao TLS rejeitada de %s", client_addr[0])
        except (ConnectionError, ValueError, OSError):
            logger.warning("Falha de comunicacao com cliente %s", client_addr[0])
        finally:
            try:
                raw_sock.close()
            except OSError:
                pass


def main() -> None:
    server = ConsultationServer()
    server.start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.stop()


if __name__ == "__main__":
    main()
