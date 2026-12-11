# FactWise - Team Project Planner

A Django-based team project planning application that provides JSON APIs for
managing users, teams, project boards, and tasks. The implementation follows the
three base interfaces supplied with the project, preserves local JSON persistence,
validates API inputs, and generates formatted board reports.

## Features

- Create, list, describe, and update users.
- Retrieve the teams associated with a user.
- Create, list, describe, and update teams.
- Add and remove team members with a 50-member team limit.
- Create project boards and assign tasks to team members.
- Update task status and close boards when work is complete.
- Export open or closed boards as readable text reports.
- Validate JSON requests, required fields, lengths, identifiers, names, statuses,
  memberships, and business rules.
- Persist records locally under `db/` without exposing file storage through the API.

## Technology Stack

| Technology | Purpose |
| --- | --- |
| Python 3.10+ | Application implementation |
| Django 5.2 | HTTP routing and JSON API responses |
| JSON files | Local persistence |
| Python `unittest` | Service and workflow testing |
| Django test `Client` | HTTP API testing |
| Django development server | Local API execution |

## Project Structure

```text
factwise-python/
|-- user_base.py
|-- team_base.py
|-- project_board_base.py
|-- manage.py
|-- requirements.txt
|-- README.md
|-- ProblemStatement.md
|-- config/
|   |-- settings.py
|   |-- urls.py
|   `-- ...
|-- planner/
|   |-- user_service.py
|   |-- team_service.py
|   |-- board_service.py
|   |-- storage.py
|   |-- validators.py
|   |-- views.py
|   `-- urls.py
|-- tests/
|   |-- test_api.py
|   |-- test_teams.py
|   `-- test_boards.py
|-- db/
|   `-- users.json, teams.json, boards.json, tasks.json
`-- out/
    `-- generated board reports
```

The supplied base classes remain the service contracts. The concrete implementations
are `UserService`, `TeamService`, and `BoardService`. HTTP routing delegates to these
classes, keeping request handling separate from domain logic.

## Installation and Setup

### Prerequisites

- Python 3.10 or later
- `pip`
- A terminal with Django support

### 1. Navigate to the project

Open a terminal in the directory containing `manage.py`.

### 2. Create a virtual environment

On Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

On Linux or macOS:

```bash
python -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```text
python -m pip install -r requirements.txt
```

### 4. Apply Django setup

The application domain uses JSON storage, so no application migration is needed
for the user, team, board, or task records:

```text
python manage.py migrate
```

Database JSON files are created automatically in `db/` when records are written.
Generated report files are written to `out/`. Neither JSON storage files nor
generated reports need to be submitted.

### 5. Verify and start the application

```text
python manage.py check
python manage.py test
python manage.py runserver
```

The API is available by default at:

```text
http://127.0.0.1:8000/api/
```

## Using the Service Classes

The concrete classes accept JSON strings and return JSON strings, as required by
the supplied base interfaces.

```python
import json

from planner.user_service import UserService
from planner.team_service import TeamService
from planner.board_service import BoardService

users = UserService()
teams = TeamService()
boards = BoardService()

user_id = json.loads(users.create_user(json.dumps({
    "name": "developer",
    "display_name": "Project Developer"
})))["id"]

team_id = json.loads(teams.create_team(json.dumps({
    "name": "Development Team",
    "description": "Software development",
    "admin": user_id
})))["id"]

board_id = json.loads(boards.create_board(json.dumps({
    "name": "Website Project",
    "description": "Develop a website",
    "team_id": team_id,
    "creation_time": "2026-12-09T10:00:00Z"
})))["id"]

task_id = json.loads(boards.add_task(json.dumps({
    "board_id": board_id,
    "title": "Design Login Page",
    "description": "Create the login interface",
    "user_id": user_id,
    "creation_time": "2026-12-09T10:00:00Z"
})))["id"]

boards.update_task_status(json.dumps({
    "id": task_id,
    "status": "COMPLETE"
}))

boards.close_board(json.dumps({"id": board_id}))
print(boards.export_board(json.dumps({"id": board_id})))
```

Repeated examples should use unique names because users and teams enforce uniqueness.

## HTTP API Reference

The HTTP layer accepts `POST` requests for service operations. JSON request bodies
are parsed by `api_dispatch`, and service JSON responses are returned with an
appropriate status code.

### User Management

| Operation | Endpoint | Example JSON body |
| --- | --- | --- |
| Create user | `POST /api/users/create/` | `{"name":"john","display_name":"John Developer"}` |
| List users | `POST /api/users/list/` | No body |
| Describe user | `POST /api/users/describe/` | `{"id":"usr_<id>"}` |
| Update user | `POST /api/users/update/` | `{"id":"usr_<id>","user":{"name":"john","display_name":"John D."}}` |
| Get user teams | `POST /api/users/teams/` | `{"id":"usr_<id>"}` |

### Team Management

| Operation | Endpoint | Example JSON body |
| --- | --- | --- |
| Create team | `POST /api/teams/create/` | `{"name":"Engineering","description":"Engineering team","admin":"usr_<id>"}` |
| List teams | `POST /api/teams/list/` | No body |
| Describe team | `POST /api/teams/describe/` | `{"id":"team_<id>"}` |
| Update team | `POST /api/teams/update/` | `{"id":"team_<id>","team":{"name":"Engineering","description":"Updated","admin":"usr_<id>"}}` |
| Add users | `POST /api/teams/add_users/` | `{"id":"team_<id>","users":["usr_<id>"]}` |
| Remove users | `POST /api/teams/remove_users/` | `{"id":"team_<id>","users":["usr_<id>"]}` |
| List team users | `POST /api/teams/users/` | `{"id":"team_<id>"}` |

### Board and Task Management

| Operation | Endpoint | Example JSON body |
| --- | --- | --- |
| Create board | `POST /api/boards/create/` | `{"name":"Website","description":"Website project","team_id":"team_<id>","creation_time":"2026-12-09T10:00:00Z"}` |
| Close board | `POST /api/boards/close/` | `{"id":"board_<id>"}` |
| Add task | `POST /api/boards/add_task/` | `{"board_id":"board_<id>","title":"Login","description":"Create login","user_id":"usr_<id>","creation_time":"2026-12-09T10:00:00Z"}` |
| Update task status | `POST /api/boards/update_task/` | `{"id":"task_<id>","status":"COMPLETE"}` |
| List open boards | `POST /api/boards/list/` | `{"id":"team_<id>"}` |
| Export board | `POST /api/boards/export/` | `{"id":"board_<id>"}` |

Example create-user request:

```json
{
  "name": "john",
  "display_name": "John Developer"
}
```

Example successful response:

```json
{
  "id": "usr_<generated-id>"
}
```

Example validation response:

```json
{
  "error": "Username already exists"
}
```

### HTTP Status Codes

| Status | Meaning |
| --- | --- |
| `200` | Service operation completed successfully |
| `400` | Invalid JSON or request data |
| `404` | Invalid module or operation |
| `405` | HTTP method other than POST |
| `500` | Unexpected server-side failure |

## Architecture and Design Decisions

### Separation of Responsibilities

The Django views handle routing and HTTP serialization. Validators parse and check
requests. Service classes implement use cases, and `JSONStorage` encapsulates
file access and CRUD behavior.

### Persistent Storage

JSON file storage was selected to satisfy the local-persistence requirement
without requiring a database server. The storage class supports validated record
insertion, lookup, update, and deletion.

Writes use a temporary file in `db/` followed by atomic replacement. This reduces
the risk of a partially written JSON file when a write fails. An in-process lock
protects storage operations in the running Python process.

### Data Integrity

IDs use UUID values with recognizable prefixes such as `usr_`, `team_`, `board_`,
and `task_`. Uniqueness and membership rules are checked before writes. Names are
compared case-insensitively with `casefold()`.

Generated timestamps use UTC ISO 8601 strings. Caller-supplied board and task
creation timestamps are accepted when they are non-empty strings.

### Validation and Exception Handling

Reusable validators require JSON objects and check string types, non-empty values,
identifier fields, and maximum lengths. Service methods raise `ValueError` for
invalid requests or business-rule violations. The HTTP layer converts those
failures into JSON error responses and hides unexpected implementation details.

### Board Export

The export operation writes a UTF-8 text report to `out/`. The report includes:

- Board name, ID, team, status, description, and lifecycle timestamps.
- Task count grouped by `OPEN`, `IN_PROGRESS`, and `COMPLETE`.
- Individual task IDs, descriptions, assigned user IDs, statuses, and timestamps.
- A clear report header and footer.

The filename combines a sanitized board name with the board ID and is returned as
`{"out_file":"<filename>.txt"}`.

## Assumptions and Business Rules

The supplied requirements leave several details open. The implementation makes
these explicit assumptions:

1. The `description` returned when describing a user is the user's display name,
   because no separate user-description field exists.
2. Usernames are immutable. A user update must repeat the current name and may
   update only `display_name`.
3. Display names allow 64 characters during creation and 128 characters during
   updates. This follows the different limits stated in the base interfaces.
4. Username, team-name, board-name, and task-title uniqueness are case-insensitive.
   A board name is unique within one team and a task title is unique within one board.
5. A team's administrator is automatically included in the team's member list and
   cannot be removed.
6. Changing the administrator to a non-member automatically adds that user to the team,
   provided the 50-member limit is not exceeded.
7. Team membership is capped at 50 members, including the administrator.
8. Adding duplicate existing members is ignored, and the response reports only the
   newly added member count.
9. Removing a member requires that member to exist in the team. The administrator
   cannot be removed.
10. The task request includes `board_id` to identify the destination board, and
    `user_id` identifies the assigned user.
11. A task may be assigned only to an existing user who belongs to the board's team.
12. New boards and tasks start with `OPEN` status.
13. Valid task statuses are `OPEN`, `IN_PROGRESS`, and `COMPLETE`; transitions are
    not restricted beyond that list.
14. Tasks cannot be added or updated after their board is closed.
15. A board may close only when every task is `COMPLETE`. A board with no tasks is
    also considered complete and may be closed.
16. Board and task `creation_time` values are optional. Generated values use UTC
    ISO 8601 format; caller-provided values are retained without format conversion.
17. Operations whose base interface does not prescribe a response body return a short
    success message or the entity ID.

## Testing

Run the complete Django test suite:

```text
python manage.py test
```

The tests cover service workflows, validation, JSON storage, team membership,
board/task rules, exports, and HTTP dispatching.

Run a focused module with:

```text
python manage.py test tests.test_api
python manage.py test tests.test_teams
python manage.py test tests.test_boards
```

## Scope and Limitations

This application is designed as a backend API for local assessment use. It does
not include a frontend, authentication, or authorization; those concerns are outside
the problem statement and this repository.

The JSON storage implementation is suitable for the intended local workload.
The in-process lock protects operations within one running Python process, but
production or multi-process deployment would require stronger concurrency handling
and a server-backed or transaction-capable database.

## Submission Notes

The submission contains source code, configuration, service implementations,
automated tests, dependency declarations, and documentation.

Database JSON files, virtual environments, caches, installed libraries, and
generated exports are excluded from source submissions and are recreated or
generated when the application runs.
