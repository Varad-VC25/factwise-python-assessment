
import json

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from planner.user_service import UserService
from planner.team_service import TeamService
from planner.board_service import BoardService


@csrf_exempt
def api_dispatch(request, module, operation):
    """
    Routes HTTP requests to the corresponding service method.
    All API responses are returned as JSON.
    """

    if request.method != "POST":
        return JsonResponse(
            {"error": "Only POST requests are allowed"},
            status=405
        )

    services = {
        "users": UserService,
        "teams": TeamService,
        "boards": BoardService
    }

    if module not in services:
        return JsonResponse({"error": "Invalid module"}, status=404)

    service = services[module]()

    available_operations = {
        "users": {
            "create": ("create_user", True),
            "list": ("list_users", False),
            "describe": ("describe_user", True),
            "update": ("update_user", True),
            "teams": ("get_user_teams", True)
        },
        "teams": {
            "create": ("create_team", True),
            "list": ("list_teams", False),
            "describe": ("describe_team", True),
            "update": ("update_team", True),
            "add_users": ("add_users_to_team", True),
            "remove_users": ("remove_users_from_team", True),
            "users": ("list_team_users", True)
        },
        "boards": {
            "create": ("create_board", True),
            "close": ("close_board", True),
            "add_task": ("add_task", True),
            "update_task": ("update_task_status", True),
            "list": ("list_boards", True),
            "export": ("export_board", True)
        }
    }

    operation_info = available_operations[module].get(operation)

    if operation_info is None:
        return JsonResponse(
            {"error": "Invalid operation"},
            status=404
        )

    method_name, requires_body = operation_info
    method = getattr(service, method_name)

    try:
        if requires_body:
            body = request.body.decode("utf-8")
            result = method(body)
        else:
            result = method()

        # Service methods return JSON strings.
        response_data = json.loads(result)

        return JsonResponse(
            response_data,
            safe=not isinstance(response_data, list)
        )

    except (ValueError, json.JSONDecodeError) as exc:
        return JsonResponse({"error": str(exc)}, status=400)

    except Exception:
        # Keep internal implementation details out of HTTP responses.
        return JsonResponse(
            {"error": "Internal server error"},
            status=500
        )

@csrf_exempt
def user_api(request, operation):
    return api_dispatch(request, "users", operation)


@csrf_exempt
def team_api(request, operation):
    return api_dispatch(request, "teams", operation)


@csrf_exempt
def board_api(request, operation):
    return api_dispatch(request, "boards", operation)