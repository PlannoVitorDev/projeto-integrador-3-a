import json
import socket
import tempfile
import threading
import unittest
from pathlib import Path

from client.network import ConsultationClient
from config import ACCESS_TOKEN, DATA_FILE
from security_utils import recv_json, send_json
from server.app import ConsultationServer


class TestConsultationSystem(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._temp_dir = tempfile.TemporaryDirectory()
        temp_path = Path(cls._temp_dir.name)
        cls._cert_path = temp_path / "server.crt"
        cls._key_path = temp_path / "server.key"
        cls._server = ConsultationServer(
            host="127.0.0.1",
            port=0,
            data_path=DATA_FILE,
            cert_path=cls._cert_path,
            key_path=cls._key_path,
            access_token=ACCESS_TOKEN,
        )
        cls._server.start()
        cls._port = cls._server.server_address[1]
        cls._thread = threading.Thread(target=cls._server.serve_forever, daemon=True)
        cls._thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls._server.stop()
        cls._thread.join(timeout=2.0)
        cls._temp_dir.cleanup()

    def _make_client(self, token: str = ACCESS_TOKEN) -> ConsultationClient:
        return ConsultationClient(
            host="127.0.0.1",
            port=self._port,
            ca_cert_path=self._cert_path,
            access_token=token,
            timeout=5.0,
        )

    def test_institution_info_and_sensitive_fields_filtered(self) -> None:
        client = self._make_client()
        response = client.request("info")
        self.assertEqual(response["status"], "ok")
        data = response["data"]
        self.assertEqual(data["sigla"], "HEMOGO")
        self.assertNotIn("codigo_interno_unidade", data)
        self.assertNotIn("responsavel_tecnico_cpf", data)

    def test_list_filter_search_and_detail(self) -> None:
        client = self._make_client()

        listed = client.request("listar")
        self.assertEqual(listed["status"], "ok")
        self.assertGreaterEqual(len(listed["data"]), 6)

        categories = client.request("categorias")
        self.assertEqual(categories["status"], "ok")
        self.assertIn("campanha", categories["data"])

        filtered = client.request("filtrar", categoria="campanha")
        self.assertEqual(filtered["status"], "ok")
        self.assertTrue(all(item["categoria"] == "campanha" for item in filtered["data"]))

        searched = client.request("buscar", termo="medula")
        self.assertEqual(searched["status"], "ok")
        self.assertEqual(len(searched["data"]), 1)
        self.assertEqual(searched["data"][0]["id"], "REG-003")

        detailed = client.request("detalhar", id="REG-001")
        self.assertEqual(detailed["status"], "ok")
        self.assertEqual(detailed["data"]["id"], "REG-001")

    def test_no_sensitive_record_data_leaked(self) -> None:
        client = self._make_client()
        listed = client.request("listar")
        serialized = json.dumps(listed, ensure_ascii=False)
        forbidden_tokens = (
            "dados_restritos",
            "responsavel_cpf",
            "contato_interno",
            "protocolo_interno",
            "observacao_administrativa",
            "111.222.333-44",
            "99999-0001",
            "ABC-1D23",
        )
        for token in forbidden_tokens:
            self.assertNotIn(token, serialized)

    def test_invalid_token_is_rejected(self) -> None:
        client = self._make_client(token="token-incorreto")
        response = client.request("listar")
        self.assertEqual(response["status"], "erro")
        self.assertIn("Nao autorizado", response["mensagem"])

    def test_unknown_action_and_missing_id_return_safe_errors(self) -> None:
        client = self._make_client()
        unknown = client.request("comando_inexistente")
        self.assertEqual(unknown["status"], "erro")

        missing = client.request("detalhar", id="REG-999")
        self.assertEqual(missing["status"], "erro")

    def test_plaintext_connection_without_tls_fails(self) -> None:
        with socket.create_connection(("127.0.0.1", self._port), timeout=3.0) as raw_sock:
            send_json(raw_sock, {"token": ACCESS_TOKEN, "acao": "info"})
            with self.assertRaises((ConnectionError, OSError, ValueError)):
                recv_json(raw_sock)


if __name__ == "__main__":
    unittest.main()
