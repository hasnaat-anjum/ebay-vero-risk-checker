"""Atomic JSON store for scan history and custom block/allow lists."""

from __future__ import annotations

import json
import os
import shutil
import tempfile
from pathlib import Path

from .models import ScanResult
from .scoring import summarise

DEFAULT_STORE_PATH = Path.home() / ".ebay-vero-risk-checker" / "store.json"
MAX_HISTORY = 500


class Store:
    """Small JSON store written atomically, keeping a .bak of the last save."""

    def __init__(self, path: str | Path | None = None):
        self.path = Path(path) if path else DEFAULT_STORE_PATH
        self.data: dict = {"history": [], "blocklist": [], "allowlist": []}
        self.load()

    # -- persistence --------------------------------------------------------
    def load(self) -> None:
        if not self.path.exists():
            return
        try:
            loaded = json.loads(self.path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            backup = self.path.with_suffix(self.path.suffix + ".bak")
            if backup.exists():
                try:
                    loaded = json.loads(backup.read_text(encoding="utf-8"))
                except (json.JSONDecodeError, OSError):
                    return
            else:
                return
        if isinstance(loaded, dict):
            for key in self.data:
                if isinstance(loaded.get(key), list):
                    self.data[key] = loaded[key]

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.path.exists():
            shutil.copyfile(self.path, self.path.with_suffix(self.path.suffix + ".bak"))
        fd, tmp_name = tempfile.mkstemp(dir=str(self.path.parent), suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(self.data, handle, indent=2, ensure_ascii=False)
                handle.write("\n")
            os.replace(tmp_name, self.path)  # atomic on POSIX and Windows
        except BaseException:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)
            raise

    # -- history --------------------------------------------------------------
    def add_results(self, results: list[ScanResult]) -> None:
        self.data["history"].extend(r.to_dict() for r in results)
        self.data["history"] = self.data["history"][-MAX_HISTORY:]
        self.save()

    def history(self, limit: int = 20) -> list[ScanResult]:
        rows = self.data["history"][-limit:] if limit > 0 else self.data["history"]
        return [ScanResult.from_dict(row) for row in reversed(rows)]

    def stats(self) -> dict:
        results = [ScanResult.from_dict(row) for row in self.data["history"]]
        summary = summarise(results)
        summary["blocklist_size"] = len(self.data["blocklist"])
        summary["allowlist_size"] = len(self.data["allowlist"])
        return summary

    # -- custom lists -----------------------------------------------------------
    def _list(self, name: str) -> list[str]:
        return list(self.data[name])

    def blocklist(self) -> list[str]:
        return self._list("blocklist")

    def allowlist(self) -> list[str]:
        return self._list("allowlist")

    def add_term(self, list_name: str, term: str) -> bool:
        """Add a term; returns False if it was already present."""
        term = term.strip()
        if not term:
            raise ValueError("Term must not be empty.")
        existing = {t.lower() for t in self.data[list_name]}
        if term.lower() in existing:
            return False
        self.data[list_name].append(term)
        self.data[list_name].sort(key=str.lower)
        self.save()
        return True

    def remove_term(self, list_name: str, term: str) -> bool:
        """Remove a term (case-insensitive); returns False if not found."""
        before = len(self.data[list_name])
        self.data[list_name] = [
            t for t in self.data[list_name] if t.lower() != term.strip().lower()
        ]
        if len(self.data[list_name]) == before:
            return False
        self.save()
        return True
