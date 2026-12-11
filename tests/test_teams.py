
import json
import unittest

from planner.user_service import UserService
from planner.team_service import TeamService


class TeamServiceTests(unittest.TestCase):

    def setUp(self):
        self.user_service = UserService()
        self.team_service = TeamService()

        self.created_users = []
        self.created_teams = []

        self.admin_id = self.create_user("team_admin")
        self.member_id = self.create_user("team_member")

    def create_user(self, name):
        response = self.user_service.create_user(json.dumps({
            "name": name,
            "display_name": name.title()
        }))

        user_id = json.loads(response)["id"]
        self.created_users.append(user_id)
        return user_id

    def tearDown(self):
        for team_id in self.created_teams:
            self.team_service.teams.delete(team_id)

        for user_id in self.created_users:
            self.user_service.users.delete(user_id)

    def test_team_management(self):

        # 1. Create team
        response = self.team_service.create_team(json.dumps({
            "name": "FactWise Backend",
            "description": "Backend development team",
            "admin": self.admin_id
        }))

        team_id = json.loads(response)["id"]
        self.created_teams.append(team_id)

        # 2. List teams
        teams = json.loads(self.team_service.list_teams())
        self.assertTrue(
            any(team["name"] == "FactWise Backend" for team in teams)
        )

        # 3. Describe team
        team = json.loads(
            self.team_service.describe_team(
                json.dumps({"id": team_id})
            )
        )
        self.assertEqual(team["admin"], self.admin_id)

        # 4. Update team
        self.team_service.update_team(json.dumps({
            "id": team_id,
            "team": {
                "name": "FactWise Engineering",
                "description": "Engineering team",
                "admin": self.admin_id
            }
        }))

        updated = json.loads(
            self.team_service.describe_team(
                json.dumps({"id": team_id})
            )
        )
        self.assertEqual(updated["name"], "FactWise Engineering")

        # 5. Add users
        self.team_service.add_users_to_team(json.dumps({
            "id": team_id,
            "users": [self.member_id]
        }))

        members = json.loads(
            self.team_service.list_team_users(
                json.dumps({"id": team_id})
            )
        )
        self.assertEqual(len(members), 2)

        # 6. Remove users
        self.team_service.remove_users_from_team(json.dumps({
            "id": team_id,
            "users": [self.member_id]
        }))

        members = json.loads(
            self.team_service.list_team_users(
                json.dumps({"id": team_id})
            )
        )
        self.assertEqual(len(members), 1)

        # 7. Verify user-team relationship
        user_teams = json.loads(
            self.user_service.get_user_teams(
                json.dumps({"id": self.admin_id})
            )
        )

        self.assertTrue(
            any(
                team["name"] == "FactWise Engineering"
                for team in user_teams
            )
        )


if __name__ == "__main__":
    unittest.main()
