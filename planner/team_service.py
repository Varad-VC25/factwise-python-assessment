
import json
import uuid

from datetime import datetime, timezone

from team_base import TeamBase
from planner.storage import JSONStorage
from planner.validators import (
    parse_request,
    validate_string,
    validate_id
)


class TeamService(TeamBase):
    """
    Concrete implementation of TeamBase.

    Handles team creation, updates, membership
    management and team user retrieval.
    """

    MAX_MEMBERS = 50

    def __init__(self):
        self.teams = JSONStorage("teams.json")
        self.users = JSONStorage("users.json")

    @staticmethod
    def _response(data):
        return json.dumps(data)

    @staticmethod
    def _timestamp():
        return datetime.now(timezone.utc).isoformat()

    def _get_team(self, team_id):
        team = self.teams.get_by_id(team_id)

        if team is None:
            raise ValueError("Team not found")

        return team

    def _validate_user(self, user_id):
        user = self.users.get_by_id(user_id)

        if user is None:
            raise ValueError(f"User not found: {user_id}")

        return user

    def create_team(self, request: str) -> str:
        data = parse_request(request)

        name = validate_string(data.get("name"), "Name", 64)
        description = validate_string(
            data.get("description"), "Description", 128
        )
        admin_id = validate_string(data.get("admin"), "Admin", 128)

        self._validate_user(admin_id)

        existing_teams = self.teams.read_all()

        if any(
            team["name"].casefold() == name.casefold()
            for team in existing_teams
        ):
            raise ValueError("Team name already exists")

        team_id = f"team_{uuid.uuid4().hex}"

        team = {
            "id": team_id,
            "name": name,
            "description": description,
            "admin": admin_id,
            "users": [admin_id],
            "creation_time": self._timestamp()
        }

        self.teams.insert(team)

        return self._response({"id": team_id})

    def list_teams(self) -> str:
        teams = self.teams.read_all()

        result = [
            {
                "name": team["name"],
                "description": team["description"],
                "creation_time": team["creation_time"],
                "admin": team["admin"]
            }
            for team in teams
        ]

        return self._response(result)

    def describe_team(self, request: str) -> str:
        data = parse_request(request)
        team_id = validate_id(data)

        team = self._get_team(team_id)

        return self._response({
            "name": team["name"],
            "description": team["description"],
            "creation_time": team["creation_time"],
            "admin": team["admin"]
        })

    def update_team(self, request: str) -> str:
        data = parse_request(request)
        team_id = validate_id(data)

        team = self._get_team(team_id)

        updated_data = data.get("team")

        if not isinstance(updated_data, dict):
            raise ValueError("Team details must be an object")

        name = validate_string(
            updated_data.get("name"), "Name", 64
        )
        description = validate_string(
            updated_data.get("description"), "Description", 128
        )
        admin_id = validate_string(
            updated_data.get("admin"), "Admin", 128
        )

        self._validate_user(admin_id)

        existing_teams = self.teams.read_all()

        if any(
            item["id"] != team_id
            and item["name"].casefold() == name.casefold()
            for item in existing_teams
        ):
            raise ValueError("Team name already exists")

        members = list(team.get("users", []))

        # Ensure the new admin is a team member.
        if admin_id not in members:
            if len(members) >= self.MAX_MEMBERS:
                raise ValueError("Team cannot exceed 50 members")

            members.append(admin_id)

        self.teams.update(team_id, {
            "name": name,
            "description": description,
            "admin": admin_id,
            "users": members
        })

        return self._response({
            "message": "Team updated successfully"
        })

    def add_users_to_team(self, request: str):
        data = parse_request(request)

        team_id = validate_id(data)
        team = self._get_team(team_id)

        user_ids = data.get("users")

        if not isinstance(user_ids, list) or not user_ids:
            raise ValueError("Users must be a non-empty list")

        if not all(isinstance(uid, str) and uid.strip() for uid in user_ids):
            raise ValueError("Every user ID must be a non-empty string")

        user_ids = list(dict.fromkeys(uid.strip() for uid in user_ids))

        current_members = list(team.get("users", []))

        # Validate every user before changing anything.
        for user_id in user_ids:
            self._validate_user(user_id)

        new_members = [
            user_id for user_id in user_ids
            if user_id not in current_members
        ]

        if len(current_members) + len(new_members) > self.MAX_MEMBERS:
            raise ValueError("Team cannot exceed 50 members")

        updated_members = current_members + new_members

        self.teams.update(team_id, {
            "users": updated_members
        })

        return self._response({
            "message": "Users added successfully",
            "added_count": len(new_members)
        })

    def remove_users_from_team(self, request: str):
        data = parse_request(request)

        team_id = validate_id(data)
        team = self._get_team(team_id)

        user_ids = data.get("users")

        if not isinstance(user_ids, list) or not user_ids:
            raise ValueError("Users must be a non-empty list")

        if not all(isinstance(uid, str) and uid.strip() for uid in user_ids):
            raise ValueError("Every user ID must be a non-empty string")

        user_ids = list(dict.fromkeys(uid.strip() for uid in user_ids))

        if team["admin"] in user_ids:
            raise ValueError("Team admin cannot be removed")

        current_members = list(team.get("users", []))

        for user_id in user_ids:
            if user_id not in current_members:
                raise ValueError(f"User is not a team member: {user_id}")

        updated_members = [
            user_id for user_id in current_members
            if user_id not in user_ids
        ]

        self.teams.update(team_id, {
            "users": updated_members
        })

        return self._response({
            "message": "Users removed successfully",
            "removed_count": len(user_ids)
        })

    def list_team_users(self, request: str):
        data = parse_request(request)

        team_id = validate_id(data)
        team = self._get_team(team_id)

        result = []

        for user_id in team.get("users", []):
            user = self._validate_user(user_id)

            result.append({
                "id": user["id"],
                "name": user["name"],
                "display_name": user["display_name"]
            })

        return self._response(result)
