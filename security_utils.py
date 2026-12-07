import hmac
import json
import ssl
import struct
from pathlib import Path
from typing import Any

from config import MAX_MESSAGE_BYTES


def create_server_ssl_context(cert_path: Path, key_path: Path) -> ssl.SSLContext:
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(certfile=str(cert_path), keyfile=str(key_path))
    return context


def create_client_ssl_context(ca_cert_path: Path) -> ssl.SSLContext:
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.load_verify_locations(cafile=str(ca_cert_path))
    context.check_hostname = True
    context.verify_mode = ssl.CERT_REQUIRED
    return context


def validate_token(provided_token: Any, expected_token: str) -> bool:
    if not isinstance(provided_token, str) or not expected_token:
        return False
    return hmac.compare_digest(
        provided_token.encode("utf-8"),
        expected_token.encode("utf-8"),
    )


def filter_fields(item: dict[str, Any], allowed_fields: tuple[str, ...]) -> dict[str, Any]:
    return {field: item[field] for field in allowed_fields if field in item}


def _recv_exact(sock: Any, num_bytes: int) -> bytes:
    chunks: list[bytes] = []
    remaining = num_bytes
    while remaining > 0:
        chunk = sock.recv(remaining)
        if not chunk:
            raise ConnectionError("Conexao encerrada durante leitura.")
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def send_json(sock: Any, payload: dict[str, Any]) -> None:
    encoded = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    if len(encoded) > MAX_MESSAGE_BYTES:
        raise ValueError("Mensagem excede o limite permitido.")
    header = struct.pack("!I", len(encoded))
    sock.sendall(header + encoded)


def recv_json(sock: Any, max_bytes: int = MAX_MESSAGE_BYTES) -> dict[str, Any]:
    header = _recv_exact(sock, 4)
    (length,) = struct.unpack("!I", header)
    if length == 0 or length > max_bytes:
        raise ValueError("Tamanho de mensagem invalido.")
    body = _recv_exact(sock, length)
    data = json.loads(body.decode("utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Formato de mensagem invalido.")
    return data
