import subprocess
from pathlib import Path

from config import CERTS_DIR, SERVER_CERT, SERVER_KEY


def ensure_certificates(
    cert_path: Path = SERVER_CERT,
    key_path: Path = SERVER_KEY,
    certs_dir: Path = CERTS_DIR,
) -> None:
    if cert_path.exists() and key_path.exists():
        return

    certs_dir.mkdir(parents=True, exist_ok=True)
    ext_config = certs_dir / "openssl_ext.cnf"
    ext_config.write_text(
        "\n".join(
            [
                "[req]",
                "distinguished_name = req_distinguished_name",
                "x509_extensions = v3_req",
                "prompt = no",
                "",
                "[req_distinguished_name]",
                "C = BR",
                "ST = GO",
                "L = Goiania",
                "O = HEMOGO",
                "CN = localhost",
                "",
                "[v3_req]",
                "subjectAltName = @alt_names",
                "keyUsage = digitalSignature, keyEncipherment",
                "extendedKeyUsage = serverAuth",
                "",
                "[alt_names]",
                "DNS.1 = localhost",
                "IP.1 = 127.0.0.1",
                "",
            ]
        ),
        encoding="utf-8",
    )

    try:
        subprocess.run(
            [
                "openssl",
                "req",
                "-x509",
                "-newkey",
                "rsa:2048",
                "-nodes",
                "-keyout",
                str(key_path),
                "-out",
                str(cert_path),
                "-days",
                "365",
                "-config",
                str(ext_config),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
    finally:
        if ext_config.exists():
            ext_config.unlink()


if __name__ == "__main__":
    ensure_certificates()
    print(f"Certificado gerado em: {SERVER_CERT}")
    print(f"Chave privada gerada em: {SERVER_KEY}")
