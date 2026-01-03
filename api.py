from http.server import HTTPServer, BaseHTTPRequestHandler
import json
from urllib.parse import urlparse, parse_qs
from storage import Storage
from models import Task, Priority, Status


class APIHandler(BaseHTTPRequestHandler):
    storage = Storage()

    def _send_json(self, data: dict, status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def _read_body(self) -> dict:
        length = int(self.headers.get("Content-Length", 0))
        if length:
            return json.loads(self.rfile.read(length))
        return {}

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/projects":
            projects = self.storage.list_projects()
            self._send_json({
                "projects": [{"id": p.id, "name": p.name, "task_count": len(p.tasks)} for p in projects]
            })

        elif path.startswith("/projects/") and "/tasks" in path:
            project_id = path.split("/")[2]
            project = self.storage.get_project(project_id)
            if project:
                self._send_json({"tasks": [t.to_dict() for t in project.tasks]})
            else:
                self._send_json({"error": "Project not found"}, 404)

        elif path.startswith("/projects/"):
            project_id = path.split("/")[2]
            project = self.storage.get_project(project_id)
            if project:
                self._send_json({
                    "id": project.id,
                    "name": project.name,
                    "tasks": [t.to_dict() for t in project.tasks],
                    "completion_rate": project.completion_rate()
                })
            else:
                self._send_json({"error": "Project not found"}, 404)

        elif path == "/stats":
            projects = self.storage.list_projects()
            total = sum(len(p.tasks) for p in projects)
            done = sum(len([t for t in p.tasks if t.status == Status.DONE]) for p in projects)
            self._send_json({
                "total_projects": len(projects),
                "total_tasks": total,
                "completed_tasks": done,
                "overdue_tasks": len(self.storage.get_all_overdue_tasks())
            })

        else:
            self._send_json({"error": "Not found"}, 404)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        body = self._read_body()

        if path == "/projects":
            name = body.get("name")
            if not name:
                self._send_json({"error": "Name required"}, 400)
                return
            project = self.storage.create_project(name)
            self._send_json({"id": project.id, "name": project.name}, 201)

        elif path.startswith("/projects/") and path.endswith("/tasks"):
            project_id = path.split("/")[2]
            title = body.get("title")
            if not title:
                self._send_json({"error": "Title required"}, 400)
                return

            priority = Priority[body.get("priority", "MEDIUM").upper()]
            task = Task(title=title, description=body.get("description", ""), priority=priority)

            if self.storage.add_task_to_project(project_id, task):
                self._send_json(task.to_dict(), 201)
            else:
                self._send_json({"error": "Project not found"}, 404)

        else:
            self._send_json({"error": "Not found"}, 404)

    def do_PATCH(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        body = self._read_body()

        parts = path.split("/")
        if len(parts) == 5 and parts[1] == "projects" and parts[3] == "tasks":
            project_id = parts[2]
            task_id = parts[4]

            if "status" in body:
                try:
                    status = Status(body["status"])
                    if self.storage.update_task_status(project_id, task_id, status):
                        self._send_json({"success": True})
                    else:
                        self._send_json({"error": "Not found"}, 404)
                except ValueError:
                    self._send_json({"error": "Invalid status"}, 400)
        else:
            self._send_json({"error": "Not found"}, 404)

    def do_OPTIONS(self) -> None:
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PATCH, DELETE")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()


def run_server(port: int = 8080) -> None:
    server = HTTPServer(("", port), APIHandler)
    print(f"Server running on http://localhost:{port}")
    server.serve_forever()


if __name__ == "__main__":
    run_server()
