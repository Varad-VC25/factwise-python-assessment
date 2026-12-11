
import json
import uuid

from datetime import datetime, timezone
from pathlib import Path

from project_board_base import ProjectBoardBase
from planner.storage import JSONStorage
from planner.validators import (
    parse_request,
    validate_string,
    validate_id
)


class BoardService(ProjectBoardBase):
    """
    Concrete implementation of ProjectBoardBase.

    Handles project boards, task assignment,
    task status updates and TXT exports.
    """

    VALID_TASK_STATUSES = {
        "OPEN",
        "IN_PROGRESS",
        "COMPLETE"
    }

    def __init__(self):
        self.boards = JSONStorage("boards.json")
        self.tasks = JSONStorage("tasks.json")
        self.teams = JSONStorage("teams.json")
        self.users = JSONStorage("users.json")

        self.output_dir = (
            Path(__file__).resolve().parent.parent / "out"
        )
        self.output_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _response(data):
        return json.dumps(data)

    @staticmethod
    def _timestamp():
        return datetime.now(timezone.utc).isoformat()

    def _get_board(self, board_id):
        board = self.boards.get_by_id(board_id)

        if board is None:
            raise ValueError("Board not found")

        return board

    def _get_team(self, team_id):
        team = self.teams.get_by_id(team_id)

        if team is None:
            raise ValueError("Team not found")

        return team

    def _get_task(self, task_id):
        task = self.tasks.get_by_id(task_id)

        if task is None:
            raise ValueError("Task not found")

        return task

    def create_board(self, request: str):
        data = parse_request(request)

        name = validate_string(data.get("name"), "Name", 64)
        description = validate_string(
            data.get("description"), "Description", 128
        )
        team_id = validate_string(data.get("team_id"), "Team ID", 128)

        self._get_team(team_id)

        existing_boards = self.boards.read_all()

        if any(
            board["team_id"] == team_id
            and board["name"].casefold() == name.casefold()
            for board in existing_boards
        ):
            raise ValueError("Board name already exists for this team")

        board_id = f"board_{uuid.uuid4().hex}"

        creation_time = data.get("creation_time") or self._timestamp()

        if not isinstance(creation_time, str) or not creation_time.strip():
            raise ValueError("Invalid creation_time")

        board = {
            "id": board_id,
            "name": name,
            "description": description,
            "team_id": team_id,
            "status": "OPEN",
            "creation_time": creation_time,
            "end_time": None
        }

        self.boards.insert(board)

        return self._response({"id": board_id})

    def close_board(self, request: str) -> str:
        data = parse_request(request)
        board_id = validate_id(data)

        board = self._get_board(board_id)

        if board["status"] == "CLOSED":
            raise ValueError("Board is already closed")

        board_tasks = [
            task for task in self.tasks.read_all()
            if task["board_id"] == board_id
        ]

        incomplete_tasks = [
            task for task in board_tasks
            if task["status"] != "COMPLETE"
        ]

        if incomplete_tasks:
            raise ValueError(
                "Cannot close board: all tasks must be COMPLETE"
            )

        self.boards.update(board_id, {
            "status": "CLOSED",
            "end_time": self._timestamp()
        })

        return self._response({
            "message": "Board closed successfully"
        })

    def add_task(self, request: str) -> str:
        data = parse_request(request)

        board_id = validate_string(
            data.get("board_id"), "Board ID", 128
        )

        board = self._get_board(board_id)

        if board["status"] != "OPEN":
            raise ValueError("Cannot add tasks to a closed board")

        title = validate_string(data.get("title"), "Title", 64)
        description = validate_string(
            data.get("description"), "Description", 128
        )
        user_id = validate_string(
            data.get("user_id"), "User ID", 128
        )

        team = self._get_team(board["team_id"])

        if user_id not in team.get("users", []):
            raise ValueError("Assigned user is not a member of the team")

        user = self.users.get_by_id(user_id)

        if user is None:
            raise ValueError("Assigned user does not exist")

        existing_tasks = self.tasks.read_all()

        if any(
            task["board_id"] == board_id
            and task["title"].casefold() == title.casefold()
            for task in existing_tasks
        ):
            raise ValueError("Task title already exists on this board")

        task_id = f"task_{uuid.uuid4().hex}"

        creation_time = data.get("creation_time") or self._timestamp()

        if not isinstance(creation_time, str) or not creation_time.strip():
            raise ValueError("Invalid creation_time")

        task = {
            "id": task_id,
            "board_id": board_id,
            "title": title,
            "description": description,
            "user_id": user_id,
            "status": "OPEN",
            "creation_time": creation_time
        }

        self.tasks.insert(task)

        return self._response({"id": task_id})

    def update_task_status(self, request: str):
        data = parse_request(request)

        task_id = validate_id(data)
        status = validate_string(
            data.get("status"), "Status", 20
        ).upper()

        if status not in self.VALID_TASK_STATUSES:
            raise ValueError("Invalid task status")

        task = self._get_task(task_id)
        board = self._get_board(task["board_id"])

        if board["status"] != "OPEN":
            raise ValueError("Cannot update tasks on a closed board")

        self.tasks.update(task_id, {
            "status": status
        })

        return self._response({
            "message": "Task status updated successfully"
        })

    def list_boards(self, request: str) -> str:
        data = parse_request(request)
        team_id = validate_id(data)

        self._get_team(team_id)

        result = [
            {
                "id": board["id"],
                "name": board["name"]
            }
            for board in self.boards.read_all()
            if board["team_id"] == team_id
            and board["status"] == "OPEN"
        ]

        return self._response(result)

    def export_board(self, request: str) -> str:
        data = parse_request(request)
        board_id = validate_id(data)

        board = self._get_board(board_id)

        board_tasks = [
            task for task in self.tasks.read_all()
            if task["board_id"] == board_id
        ]

        lines = [
            "=" * 72,
            f"PROJECT BOARD: {board['name']}",
            "=" * 72,
            "",
            f"Description : {board['description']}",
            f"Board ID    : {board['id']}",
            f"Team ID     : {board['team_id']}",
            f"Status      : {board['status']}",
            f"Created     : {board['creation_time']}",
            f"Closed      : {board['end_time'] or 'Not closed'}",
            "",
            "-" * 72,
            f"TASK SUMMARY ({len(board_tasks)} tasks)",
            "-" * 72,
            ""
        ]

        status_counts = {
            status: sum(
                1 for task in board_tasks
                if task["status"] == status
            )
            for status in self.VALID_TASK_STATUSES
        }

        for status, count in status_counts.items():
            lines.append(f"{status:<15}: {count}")

        lines.extend([
            "",
            "-" * 72,
            "TASK DETAILS",
            "-" * 72,
            ""
        ])

        for index, task in enumerate(board_tasks, start=1):
            lines.extend([
                f"Task {index}: {task['title']}",
                f"  ID          : {task['id']}",
                f"  Description : {task['description']}",
                f"  Assigned To : {task['user_id']}",
                f"  Status      : {task['status']}",
                f"  Created     : {task['creation_time']}",
                ""
            ])

        lines.extend([
            "=" * 72,
            "END OF PROJECT BOARD REPORT",
            "=" * 72
        ])

        safe_name = "".join(
            char if char.isalnum() or char in "-_" else "_"
            for char in board["name"]
        )

        filename = f"{safe_name}_{board_id}.txt"
        file_path = self.output_dir / filename

        file_path.write_text(
            "\n".join(lines),
            encoding="utf-8"
        )

        return self._response({
            "out_file": filename
        })
