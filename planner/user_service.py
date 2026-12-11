
import json
import uuid

from datetime import datetime, timezone

from user_base import UserBase
from planner.storage import JSONStorage
from planner.validators import (
    parse_request,
    validate_string,
    validate_id
)


class UserService(UserBase):
    """
    Concrete implementation of UserBase.

    Handles user creation, retrieval, updating
    and team association lookup.
    """

    def __init__(self):
        self.users = JSONStorage("users.json")
        self.teams = JSONStorage("teams.json")

    @staticmethod
    def _response(data):
        """Convert Python data into a JSON response string."""
        return json.dumps(data)

    @staticmethod
    def _timestamp():
        """Return current UTC timestamp."""
        return datetime.now(timezone.utc).isoformat()

    def create_user(self, request: str) -> str:
        data = parse_request(request)

        name = validate_string(data.get("name"), "Name", 64)
        display_name = validate_string(
            data.get("display_name"),
            "Display name",
            64
        )

        existing_users = self.users.read_all()

        if any(
            user["name"].casefold() == name.casefold()
            for user in existing_users
        ):
            raise ValueError("Username already exists")

        user_id = f"usr_{uuid.uuid4().hex}"

        user = {
            "id": user_id,
            "name": name,
            "display_name": display_name,
            "creation_time": self._timestamp()
        }

        self.users.insert(user)

        return self._response({"id": user_id})

    def list_users(self) -> str:
        users = self.users.read_all()

        result = [
            {
                "name": user["name"],
                "display_name": user["display_name"],
                "creation_time": user["creation_time"]
            }
            for user in users
        ]

        return self._response(result)

    def describe_user(self, request: str) -> str:
        data = parse_request(request)
        user_id = validate_id(data)

        user = self.users.get_by_id(user_id)

        if user is None:
            raise ValueError("User not found")

        return self._response({
            "name": user["name"],
            "description": user["display_name"],
            "creation_time": user["creation_time"]
        })

    def update_user(self, request: str) -> str:
        data = parse_request(request)
        user_id = validate_id(data)

        user = self.users.get_by_id(user_id)

        if user is None:
            raise ValueError("User not found")

        updated_data = data.get("user")

        if not isinstance(updated_data, dict):
            raise ValueError("User details must be an object")

        # Username is immutable.
        if "name" not in updated_data:
            raise ValueError("Name is required")

        requested_name = validate_string(
            updated_data["name"],
            "Name",
            64
        )

        if requested_name != user["name"]:
            raise ValueError("Username cannot be updated")

        display_name = validate_string(
            updated_data.get("display_name"),
            "Display name",
            128
        )

        self.users.update(
            user_id,
            {"display_name": display_name}
        )

        return self._response({
            "message": "User updated successfully"
        })

    def get_user_teams(self, request: str) -> str:
        data = parse_request(request)
        user_id = validate_id(data)

        user = self.users.get_by_id(user_id)

        if user is None:
            raise ValueError("User not found")

        all_teams = self.teams.read_all()

        result = [
            {
                "name": team["name"],
                "description": team["description"],
                "creation_time": team["creation_time"]
            }
            for team in all_teams
            if user_id in team.get("users", [])
        ]

        return self._response(result)
