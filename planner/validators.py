
import json


def parse_request(request: str) -> dict:
    """Convert a JSON request string into a dictionary."""

    if not isinstance(request, str):
        raise ValueError("Request must be a JSON string")

    try:
        data = json.loads(request)
    except json.JSONDecodeError as exc:
        raise ValueError("Invalid JSON request") from exc

    if not isinstance(data, dict):
        raise ValueError("Request must contain a JSON object")

    return data


def validate_string(value, field_name, max_length):
    """Validate a required string field."""

    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a string")

    value = value.strip()

    if not value:
        raise ValueError(f"{field_name} cannot be empty")

    if len(value) > max_length:
        raise ValueError(
            f"{field_name} cannot exceed {max_length} characters"
        )

    return value


def validate_id(data: dict) -> str:
    """Validate and return an entity ID."""

    if "id" not in data:
        raise ValueError("ID is required")

    return validate_string(data["id"], "ID", 128)
