import json
from pathlib import Path
from datetime import datetime
from models import Task, Project, Priority, Status


class Storage:
    def __init__(self, data_dir: str = "./data"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(exist_ok=True)
        self.projects_file = self.data_dir / "projects.json"
        self._projects: dict[str, Project] = {}
        self._load()

    def _load(self) -> None:
        if self.projects_file.exists():
            with open(self.projects_file, "r") as f:
                data = json.load(f)
                for proj_data in data:
                    tasks = []
                    for t in proj_data.get("tasks", []):
                        task = Task(
                            title=t["title"],
                            description=t.get("description", ""),
                            priority=Priority[t["priority"]],
                            status=Status(t["status"]),
                            id=t["id"],
                            tags=t.get("tags", [])
                        )
                        task.created_at = datetime.fromisoformat(t["created_at"])
                        if t.get("due_date"):
                            task.due_date = datetime.fromisoformat(t["due_date"])
                        tasks.append(task)
                    project = Project(name=proj_data["name"], id=proj_data["id"])
                    project.tasks = tasks
                    self._projects[project.id] = project

    def _save(self) -> None:
        data = []
        for project in self._projects.values():
            proj_data = {
                "id": project.id,
                "name": project.name,
                "tasks": [t.to_dict() for t in project.tasks]
            }
            data.append(proj_data)
        with open(self.projects_file, "w") as f:
            json.dump(data, f, indent=2)

    def create_project(self, name: str) -> Project:
        project = Project(name=name)
        self._projects[project.id] = project
        self._save()
        return project

    def get_project(self, project_id: str) -> Project | None:
        return self._projects.get(project_id)

    def list_projects(self) -> list[Project]:
        return list(self._projects.values())

    def delete_project(self, project_id: str) -> bool:
        if project_id in self._projects:
            del self._projects[project_id]
            self._save()
            return True
        return False

    def add_task_to_project(self, project_id: str, task: Task) -> bool:
        project = self.get_project(project_id)
        if project:
            project.add_task(task)
            self._save()
            return True
        return False

    def update_task_status(self, project_id: str, task_id: str, status: Status) -> bool:
        project = self.get_project(project_id)
        if project:
            for task in project.tasks:
                if task.id == task_id:
                    task.status = status
                    self._save()
                    return True
        return False

    def get_all_overdue_tasks(self) -> list[tuple[Project, Task]]:
        overdue = []
        for project in self._projects.values():
            for task in project.tasks:
                if task.is_overdue():
                    overdue.append((project, task))
        return overdue
