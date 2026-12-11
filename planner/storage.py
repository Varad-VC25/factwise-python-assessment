import json
import os
import tempfile
from pathlib import Path
from threading import RLock
from typing import Any


# Project root directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Database directory
DB_DIR = BASE_DIR / "db"


class StorageError(Exception):
    """Raised when a storage operation fails."""
    pass


class JSONStorage:
    """
    Handles local JSON file persistence.

    Features:
    - Read records
    - Write records
    - Insert records
    - Find records by ID
    - Update records
    - Delete records
    - Atomic file replacement
    """

    _lock = RLock()

    def __init__(self, filename: str):
        if not filename.endswith(".json"):
            raise ValueError("Storage filename must end with .json")

        if Path(filename).name != filename:
            raise ValueError("Invalid storage filename")

        self.file_path = DB_DIR / filename

        # Create database directory if it does not exist
        DB_DIR.mkdir(parents=True, exist_ok=True)

    def read_all(self) -> list[dict[str, Any]]:
        """Read all records from the JSON file."""

        with self._lock:
            if not self.file_path.exists():
                return []

            try:
                with self.file_path.open("r", encoding="utf-8") as file:
                    data = json.load(file)

                if not isinstance(data, list):
                    raise StorageError(
                        f"Invalid data format in {self.file_path.name}"
                    )

                if not all(isinstance(item, dict) for item in data):
                    raise StorageError(
                        f"Invalid record found in {self.file_path.name}"
                    )

                return data

            except json.JSONDecodeError as exc:
                raise StorageError(
                    f"Corrupted JSON file: {self.file_path.name}"
                ) from exc

            except OSError as exc:
                raise StorageError(
                    f"Unable to read {self.file_path.name}"
                ) from exc

    def write_all(self, records: list[dict[str, Any]]) -> None:
        """Write all records safely to the JSON file."""

        if not isinstance(records, list):
            raise ValueError("Records must be a list")

        if not all(isinstance(item, dict) for item in records):
            raise ValueError("Every record must be a dictionary")

        temp_path = None

        with self._lock:
            try:
                # Create a temporary file in the same directory
                with tempfile.NamedTemporaryFile(
                    mode="w",
                    encoding="utf-8",
                    dir=DB_DIR,
                    suffix=".tmp",
                    delete=False
                ) as temp_file:

                    temp_path = Path(temp_file.name)

                    json.dump(
                        records,
                        temp_file,
                        indent=4,
                        ensure_ascii=False
                    )

                    temp_file.flush()
                    os.fsync(temp_file.fileno())

                # Replace old file with new file
                os.replace(temp_path, self.file_path)

            except (OSError, TypeError, ValueError) as exc:
                raise StorageError(
                    f"Unable to write {self.file_path.name}"
                ) from exc

            finally:
                if temp_path and temp_path.exists():
                    temp_path.unlink()

    def insert(self, record: dict[str, Any]) -> None:
        """Insert a new record."""

        if not isinstance(record, dict):
            raise ValueError("Record must be a dictionary")

        if not record.get("id"):
            raise ValueError("Record must contain an ID")

        with self._lock:
            records = self.read_all()

            if any(item.get("id") == record["id"] for item in records):
                raise ValueError("Record ID already exists")

            records.append(record)
            self.write_all(records)

    def get_by_id(self, record_id: str) -> dict[str, Any] | None:
        """Find a record using its ID."""

        records = self.read_all()

        for record in records:
            if record.get("id") == record_id:
                return record

        return None

    def update(
        self,
        record_id: str,
        updates: dict[str, Any]
    ) -> bool:
        """Update an existing record."""

        if not isinstance(updates, dict):
            raise ValueError("Updates must be a dictionary")

        if "id" in updates:
            raise ValueError("Record ID cannot be changed")

        with self._lock:
            records = self.read_all()

            for record in records:
                if record.get("id") == record_id:
                    record.update(updates)
                    self.write_all(records)
                    return True

            return False

    def delete(self, record_id: str) -> bool:
        """Delete a record using its ID."""

        with self._lock:
            records = self.read_all()

            updated_records = [
                record for record in records
                if record.get("id") != record_id
            ]

            if len(updated_records) == len(records):
                return False

            self.write_all(updated_records)
            return True