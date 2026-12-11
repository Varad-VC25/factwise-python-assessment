
import json
import unittest

from planner.user_service import UserService
from planner.team_service import TeamService
from planner.board_service import BoardService


class BoardServiceTests(unittest.TestCase):

    def setUp(self):
        self.users = UserService()
        self.teams = TeamService()
        self.boards = BoardService()

        self.created_users = []
        self.created_teams = []
        self.created_boards = []
        self.created_tasks = []

        self.admin_id = self.create_user("board_admin")
        self.member_id = self.create_user("board_member")

        team_response = self.teams.create_team(json.dumps({
            "name": "Board Test Team",
            "description": "Testing board functionality",
            "admin": self.admin_id
        }))

        self.team_id = json.loads(team_response)["id"]
        self.created_teams.append(self.team_id)

        self.teams.add_users_to_team(json.dumps({
            "id": self.team_id,
            "users": [self.member_id]
        }))

    def create_user(self, name):
        response = self.users.create_user(json.dumps({
            "name": name,
            "display_name": name.title()
        }))

        user_id = json.loads(response)["id"]
        self.created_users.append(user_id)

        return user_id

    def tearDown(self):
        for task_id in self.created_tasks:
            self.boards.tasks.delete(task_id)

        for board_id in self.created_boards:
            self.boards.boards.delete(board_id)

        for team_id in self.created_teams:
            self.teams.teams.delete(team_id)

        for user_id in self.created_users:
            self.users.users.delete(user_id)

    def test_complete_board_workflow(self):

        # 1. Create board
        response = self.boards.create_board(json.dumps({
            "name": "Payment Platform",
            "description": "Payment development board",
            "team_id": self.team_id
        }))

        board_id = json.loads(response)["id"]
        self.created_boards.append(board_id)

        # 2. List open boards
        open_boards = json.loads(
            self.boards.list_boards(
                json.dumps({"id": self.team_id})
            )
        )

        self.assertTrue(
            any(board["id"] == board_id for board in open_boards)
        )

        # 3. Add task
        response = self.boards.add_task(json.dumps({
            "board_id": board_id,
            "title": "Implement Payment API",
            "description": "Build payment endpoint",
            "user_id": self.member_id
        }))

        task_id = json.loads(response)["id"]
        self.created_tasks.append(task_id)

        # 4. Verify task starts OPEN
        task = self.boards.tasks.get_by_id(task_id)
        self.assertEqual(task["status"], "OPEN")

        # 5. Update status
        self.boards.update_task_status(json.dumps({
            "id": task_id,
            "status": "IN_PROGRESS"
        }))

        task = self.boards.tasks.get_by_id(task_id)
        self.assertEqual(task["status"], "IN_PROGRESS")

        # 6. Board cannot close with incomplete task
        with self.assertRaises(ValueError):
            self.boards.close_board(json.dumps({
                "id": board_id
            }))

        # 7. Complete task
        self.boards.update_task_status(json.dumps({
            "id": task_id,
            "status": "COMPLETE"
        }))

        # 8. Export board
        export_response = json.loads(
            self.boards.export_board(
                json.dumps({"id": board_id})
            )
        )

        export_path = self.boards.output_dir / export_response["out_file"]

        self.assertTrue(export_path.exists())
        self.assertIn(
            "Payment Platform",
            export_path.read_text(encoding="utf-8")
        )

        # 9. Close board
        self.boards.close_board(json.dumps({
            "id": board_id
        }))

        board = self.boards.boards.get_by_id(board_id)
        self.assertEqual(board["status"], "CLOSED")
        self.assertIsNotNone(board["end_time"])

        # 10. Closed board should not appear in open boards
        open_boards = json.loads(
            self.boards.list_boards(
                json.dumps({"id": self.team_id})
            )
        )

        self.assertFalse(
            any(board["id"] == board_id for board in open_boards)
        )

        # 11. Cannot add task to closed board
        with self.assertRaises(ValueError):
            self.boards.add_task(json.dumps({
                "board_id": board_id,
                "title": "Another task",
                "description": "Should fail",
                "user_id": self.member_id
            }))


if __name__ == "__main__":
    unittest.main()
