import sys
from datetime import datetime, timedelta
from storage import Storage
from models import Task, Priority, Status


class CLI:
    def __init__(self):
        self.storage = Storage()
        self.commands = {
            "new-project": self.new_project,
            "list-projects": self.list_projects,
            "add-task": self.add_task,
            "list-tasks": self.list_tasks,
            "update-status": self.update_status,
            "overdue": self.show_overdue,
            "stats": self.show_stats,
            "help": self.show_help
        }

    def run(self, args: list[str]) -> None:
        if not args:
            self.show_help()
            return

        cmd = args[0]
        if cmd in self.commands:
            self.commands[cmd](args[1:])
        else:
            print(f"Unknown command: {cmd}")
            self.show_help()

    def new_project(self, args: list[str]) -> None:
        if not args:
            print("Usage: new-project <name>")
            return
        name = " ".join(args)
        project = self.storage.create_project(name)
        print(f"Created project '{name}' with ID: {project.id}")

    def list_projects(self, args: list[str]) -> None:
        projects = self.storage.list_projects()
        if not projects:
            print("No projects found.")
            return
        for p in projects:
            done = len([t for t in p.tasks if t.status == Status.DONE])
            total = len(p.tasks)
            print(f"[{p.id}] {p.name} ({done}/{total} tasks done)")

    def add_task(self, args: list[str]) -> None:
        if len(args) < 2:
            print("Usage: add-task <project_id> <title> [--priority LOW|MEDIUM|HIGH|URGENT] [--due DAYS]")
            return

        project_id = args[0]
        title_parts = []
        priority = Priority.MEDIUM
        due_date = None

        i = 1
        while i < len(args):
            if args[i] == "--priority" and i + 1 < len(args):
                priority = Priority[args[i + 1].upper()]
                i += 2
            elif args[i] == "--due" and i + 1 < len(args):
                days = int(args[i + 1])
                due_date = datetime.now() + timedelta(days=days)
                i += 2
            else:
                title_parts.append(args[i])
                i += 1

        title = " ".join(title_parts)
        task = Task(title=title, priority=priority, due_date=due_date)

        if self.storage.add_task_to_project(project_id, task):
            print(f"Added task '{title}' to project {project_id}")
        else:
            print(f"Project {project_id} not found")

    def list_tasks(self, args: list[str]) -> None:
        if not args:
            print("Usage: list-tasks <project_id>")
            return

        project = self.storage.get_project(args[0])
        if not project:
            print("Project not found")
            return

        if not project.tasks:
            print("No tasks in this project")
            return

        for task in project.tasks:
            status_icon = {"todo": "○", "in_progress": "◐", "done": "●", "archived": "▣"}
            priority_icon = {"LOW": "↓", "MEDIUM": "-", "HIGH": "↑", "URGENT": "⚡"}
            overdue = " [OVERDUE]" if task.is_overdue() else ""
            print(f"  {status_icon[task.status.value]} [{task.id}] {task.title} {priority_icon[task.priority.name]}{overdue}")

    def update_status(self, args: list[str]) -> None:
        if len(args) < 3:
            print("Usage: update-status <project_id> <task_id> <status>")
            return

        project_id, task_id, status_str = args[0], args[1], args[2]
        try:
            status = Status(status_str.lower())
            if self.storage.update_task_status(project_id, task_id, status):
                print(f"Updated task {task_id} to {status.value}")
            else:
                print("Task or project not found")
        except ValueError:
            print(f"Invalid status. Use: todo, in_progress, done, archived")

    def show_overdue(self, args: list[str]) -> None:
        overdue = self.storage.get_all_overdue_tasks()
        if not overdue:
            print("No overdue tasks!")
            return
        print(f"Found {len(overdue)} overdue task(s):")
        for project, task in overdue:
            print(f"  [{project.name}] {task.title} (due: {task.due_date.strftime('%Y-%m-%d')})")

    def show_stats(self, args: list[str]) -> None:
        projects = self.storage.list_projects()
        total_tasks = sum(len(p.tasks) for p in projects)
        done_tasks = sum(len([t for t in p.tasks if t.status == Status.DONE]) for p in projects)
        overdue = len(self.storage.get_all_overdue_tasks())

        print(f"Projects: {len(projects)}")
        print(f"Total tasks: {total_tasks}")
        print(f"Completed: {done_tasks}")
        print(f"Overdue: {overdue}")
        if total_tasks > 0:
            print(f"Completion rate: {(done_tasks/total_tasks)*100:.1f}%")

    def show_help(self, args: list[str] = None) -> None:
        print("Task Tracker CLI")
        print("Commands:")
        print("  new-project <name>              Create a new project")
        print("  list-projects                   List all projects")
        print("  add-task <pid> <title> [opts]   Add task to project")
        print("  list-tasks <pid>                List tasks in project")
        print("  update-status <pid> <tid> <s>   Update task status")
        print("  overdue                         Show overdue tasks")
        print("  stats                           Show statistics")


if __name__ == "__main__":
    cli = CLI()
    cli.run(sys.argv[1:])
