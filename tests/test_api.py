
import os
import json
import unittest

# Configure Django before importing Django test utilities.
os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE",
    "config.settings"
)

import django
django.setup()

from django.test import Client

from planner.storage import JSONStorage


class FactWiseAPITests(unittest.TestCase):

    def setUp(self):
        self.client = Client(enforce_csrf_checks=False)

        self.user_store = JSONStorage("users.json")
        self.team_store = JSONStorage("teams.json")
        self.board_store = JSONStorage("boards.json")
        self.task_store = JSONStorage("tasks.json")

        self.created_users = []
        self.created_teams = []
        self.created_boards = []
        self.created_tasks = []
        self.exported_files = []

    def post(self, url, data=None):
        response = self.client.post(
            url,
            data=json.dumps(data) if data is not None else "",
            content_type="application/json"
        )

        self.assertEqual(
            response.status_code,
            200,
            f"{url} failed: {response.content.decode()}"
        )

        return response.json()

    def test_all_18_api_operations(self):

        # ---------------- USER APIs ----------------

        # 1. Create user
        admin = self.post("/api/users/create/", {
            "name": "api_admin_test",
            "display_name": "API Admin"
        })

        admin_id = admin["id"]
        self.created_users.append(admin_id)

        # 2. List users
        users = self.post("/api/users/list/")
        self.assertTrue(
            any(user["name"] == "api_admin_test" for user in users)
        )

        # 3. Describe user
        description = self.post("/api/users/describe/", {
            "id": admin_id
        })
        self.assertEqual(description["name"], "api_admin_test")

        # 4. Update user
        self.post("/api/users/update/", {
            "id": admin_id,
            "user": {
                "name": "api_admin_test",
                "display_name": "Updated Admin"
            }
        })

        # 5. Get user teams
        self.post("/api/users/teams/", {
            "id": admin_id
        })

        # Create second user
        member = self.post("/api/users/create/", {
            "name": "api_member_test",
            "display_name": "API Member"
        })

        member_id = member["id"]
        self.created_users.append(member_id)

        # ---------------- TEAM APIs ----------------

        # 6. Create team
        team = self.post("/api/teams/create/", {
            "name": "API Integration Team",
            "description": "Integration testing",
            "admin": admin_id
        })

        team_id = team["id"]
        self.created_teams.append(team_id)

        # 7. List teams
        self.post("/api/teams/list/")

        # 8. Describe team
        self.post("/api/teams/describe/", {
            "id": team_id
        })

        # 9. Update team
        self.post("/api/teams/update/", {
            "id": team_id,
            "team": {
                "name": "API Integration Team Updated",
                "description": "Updated integration testing",
                "admin": admin_id
            }
        })

        # 10. Add users
        self.post("/api/teams/add_users/", {
            "id": team_id,
            "users": [member_id]
        })

        # 11. List team users
        members = self.post("/api/teams/users/", {
            "id": team_id
        })
        self.assertEqual(len(members), 2)

        # 12. Remove users
        self.post("/api/teams/remove_users/", {
            "id": team_id,
            "users": [member_id]
        })

        # Add member again for task assignment
        self.post("/api/teams/add_users/", {
            "id": team_id,
            "users": [member_id]
        })

        # ---------------- BOARD APIs ----------------

        # 13. Create board
        board = self.post("/api/boards/create/", {
            "name": "API Test Board",
            "description": "Board integration testing",
            "team_id": team_id
        })

        board_id = board["id"]
        self.created_boards.append(board_id)

        # 14. List boards
        boards = self.post("/api/boards/list/", {
            "id": team_id
        })
        self.assertTrue(
            any(item["id"] == board_id for item in boards)
        )

        # 15. Add task
        task = self.post("/api/boards/add_task/", {
            "board_id": board_id,
            "title": "API Test Task",
            "description": "Testing task endpoint",
            "user_id": member_id
        })

        task_id = task["id"]
        self.created_tasks.append(task_id)

        # 16. Update task status
        self.post("/api/boards/update_task/", {
            "id": task_id,
            "status": "COMPLETE"
        })

        # 17. Close board
        self.post("/api/boards/close/", {
            "id": board_id
        })

        # 18. Export board
        export = self.post("/api/boards/export/", {
            "id": board_id
        })

        self.assertIn("out_file", export)

        export_path = (
            self.board_store.file_path.parent.parent
            / "out"
            / export["out_file"]
        )

        self.assertTrue(export_path.exists())
        self.exported_files.append(export_path)

        print("\nAll 18 Django API operations passed!")

    def tearDown(self):
        for task_id in self.created_tasks:
            self.task_store.delete(task_id)

        for board_id in self.created_boards:
            self.board_store.delete(board_id)

        for team_id in self.created_teams:
            self.team_store.delete(team_id)

        for user_id in self.created_users:
            self.user_store.delete(user_id)

        for file_path in self.exported_files:
            file_path.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
