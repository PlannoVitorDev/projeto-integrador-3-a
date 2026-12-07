import json
from pathlib import Path
from typing import Any

from config import DATA_FILE, PUBLIC_INSTITUTION_FIELDS, PUBLIC_RECORD_FIELDS
from security_utils import filter_fields


class InstitutionalRepository:
    def __init__(self, data_path: Path = DATA_FILE) -> None:
        self._data_path = data_path
        raw_data = self._load_raw()
        self._instituicao = filter_fields(
            raw_data.get("instituicao", {}),
            PUBLIC_INSTITUTION_FIELDS,
        )
        self._registros = [
            filter_fields(item, PUBLIC_RECORD_FIELDS)
            for item in raw_data.get("registros", [])
            if isinstance(item, dict)
        ]

    def _load_raw(self) -> dict[str, Any]:
        with self._data_path.open("r", encoding="utf-8") as file:
            loaded = json.load(file)
        if not isinstance(loaded, dict):
            raise ValueError("Arquivo de dados deve conter um objeto JSON.")
        return loaded

    def get_institution_info(self) -> dict[str, Any]:
        return dict(self._instituicao)

    def list_categories(self) -> list[str]:
        categories = {
            str(item["categoria"]).strip().lower()
            for item in self._registros
            if "categoria" in item
        }
        return sorted(categories)

    def list_all(self) -> list[dict[str, Any]]:
        return [dict(item) for item in self._registros]

    def filter_by_category(self, category: str) -> list[dict[str, Any]]:
        normalized = category.strip().lower()
        return [
            dict(item)
            for item in self._registros
            if str(item.get("categoria", "")).strip().lower() == normalized
        ]

    def search(self, term: str) -> list[dict[str, Any]]:
        normalized = term.strip().lower()
        if not normalized:
            return []
        searchable_fields = ("id", "categoria", "titulo", "local", "requisitos", "status")
        results: list[dict[str, Any]] = []
        for item in self._registros:
            if any(
                normalized in str(item.get(field, "")).lower()
                for field in searchable_fields
            ):
                results.append(dict(item))
        return results

    def get_by_id(self, record_id: str) -> dict[str, Any] | None:
        normalized = record_id.strip().upper()
        for item in self._registros:
            if str(item.get("id", "")).strip().upper() == normalized:
                return dict(item)
        return None
