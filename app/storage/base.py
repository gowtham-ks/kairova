from abc import ABC, abstractmethod
from pathlib import Path


class StorageProvider(ABC):
    @abstractmethod
    def save(self, name: str, source: Path) -> None: ...

    @abstractmethod
    def fetch(self, name: str, destination: Path) -> None: ...

    @abstractmethod
    def list(self) -> list[dict]: ...

    @abstractmethod
    def delete(self, name: str) -> None: ...
