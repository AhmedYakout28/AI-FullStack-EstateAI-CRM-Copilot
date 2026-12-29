from __future__ import annotations
from pathlib import Path
from uuid import uuid4

class LocalStorage:
    def __init__(self, base: Path):
        self.base = base
        self.base.mkdir(parents=True, exist_ok=True)
    def put(self, organization_id: int, namespace: str, filename: str, data: bytes) -> str:
        suffix = Path(filename).suffix.lower()
        key = f'{organization_id}/{namespace}/{uuid4().hex}{suffix}'
        path = self.base / key
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return key
    def read(self, key: str) -> bytes:
        path = (self.base / key).resolve()
        if self.base.resolve() not in path.parents:
            raise ValueError('Invalid storage key')
        return path.read_bytes()
    def delete(self, key: str) -> None:
        path = (self.base / key).resolve()
        if self.base.resolve() not in path.parents:
            raise ValueError('Invalid storage key')
        if path.exists(): path.unlink()
