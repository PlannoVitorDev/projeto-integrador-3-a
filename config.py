import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "data" / "instituicao.json"
CERTS_DIR = BASE_DIR / "certs"
SERVER_CERT = CERTS_DIR / "server.crt"
SERVER_KEY = CERTS_DIR / "server.key"

HOST = os.environ.get("HEMOGO_HOST", "127.0.0.1")
PORT = int(os.environ.get("HEMOGO_PORT", "8443"))
ACCESS_TOKEN = os.environ.get("HEMOGO_ACCESS_TOKEN", "hemogo-consulta-2026")
MAX_MESSAGE_BYTES = 65536
SOCKET_TIMEOUT = 10.0

PUBLIC_INSTITUTION_FIELDS = (
    "nome",
    "sigla",
    "tipo",
    "cidade",
    "endereco",
    "telefone_publico",
    "horario_geral",
)

PUBLIC_RECORD_FIELDS = (
    "id",
    "categoria",
    "titulo",
    "horario",
    "local",
    "requisitos",
    "status",
    "telefone_publico",
    "atualizado_em",
)
