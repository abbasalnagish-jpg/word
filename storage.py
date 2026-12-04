"""Project & file storage for Code Zone IDE.

All user data lives under one root directory:
  - on device: the Flet app storage dir (FLET_APP_STORAGE_DATA)
  - on desktop / in tests: $CZIDE_STORAGE_ROOT or ./app_data next to the app

Layout:
  <root>/projects/<ProjectName>/...files...
  <root>/recent.json     (most-recent-first list of project names)
  <root>/settings.json  (managed by settings.py)

Every path is validated so file operations can never escape the root.
"""

import json
import os
import re
import shutil

MAX_RECENT = 8
_NAME_RE = re.compile(r"^[\w\- ]+$", re.UNICODE)


class StorageError(Exception):
    pass


def default_root() -> str:
    override = os.environ.get("CZIDE_STORAGE_ROOT")
    if override:
        return override
    env = os.environ.get("FLET_APP_STORAGE_DATA")
    if env:
        return env
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "app_data")


class Storage:
    def __init__(self, root: str | None = None):
        self.root = os.path.abspath(root or default_root())
        self.projects_dir = os.path.join(self.root, "projects")
        self.recent_path = os.path.join(self.root, "recent.json")
        os.makedirs(self.projects_dir, exist_ok=True)

    # -- safety helpers --------------------------------------------------
    def _check_project_name(self, name: str) -> str:
        name = (name or "").strip()
        if not name:
            raise StorageError("Project name is empty.")
        if name in (".", "..") or "/" in name or "\\" in name:
            raise StorageError("Project name contains invalid characters.")
        if not _NAME_RE.match(name):
            raise StorageError(
                "Project name may only contain letters, digits, spaces, '-' and '_'."
            )
        return name

    def project_path(self, name: str) -> str:
        name = self._check_project_name(name)
        path = os.path.realpath(os.path.join(self.projects_dir, name))
        if os.path.commonpath([path, os.path.realpath(self.projects_dir)]) != os.path.realpath(
            self.projects_dir
        ):
            raise StorageError("Invalid project path.")
        return path

    def file_path(self, project: str, relpath: str) -> str:
        base = self.project_path(project)
        rel = (relpath or "").replace("\\", "/").strip("/")
        if not rel or rel.startswith("/") or ".." in rel.split("/"):
            raise StorageError("Invalid file path.")
        path = os.path.realpath(os.path.join(base, rel))
        if os.path.commonpath([path, base]) != base:
            raise StorageError("File path escapes the project folder.")
        return path

    # -- projects ---------------------------------------------------------
    def list_projects(self) -> list:
        if not os.path.isdir(self.projects_dir):
            return []
        return sorted(
            d
            for d in os.listdir(self.projects_dir)
            if os.path.isdir(os.path.join(self.projects_dir, d))
        )

    def project_exists(self, name: str) -> bool:
        try:
            return os.path.isdir(self.project_path(name))
        except StorageError:
            return False

    def create_project(self, name: str, files: dict | None = None) -> str:
        name = self._check_project_name(name)
        path = self.project_path(name)
        if os.path.exists(path):
            raise StorageError(f"A project named '{name}' already exists.")
        os.makedirs(path)
        for rel, content in (files or {}).items():
            self.write_file(name, rel, content)
        self.touch_recent(name)
        return name

    def delete_project(self, name: str) -> None:
        path = self.project_path(name)
        if os.path.isdir(path):
            shutil.rmtree(path)
        recent = [r for r in self.get_recent() if r != name]
        self._save_recent(recent)

    # -- files ------------------------------------------------------------
    def list_files(self, project: str) -> list:
        base = self.project_path(project)
        out = []
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = [
                d for d in dirnames if d != "__pycache__" and not d.startswith(".")
            ]
            for fn in filenames:
                full = os.path.join(dirpath, fn)
                rel = os.path.relpath(full, base).replace(os.sep, "/")
                out.append(rel)
        return sorted(out)

    def read_file(self, project: str, relpath: str) -> str:
        path = self.file_path(project, relpath)
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()

    def write_file(self, project: str, relpath: str, content: str) -> None:
        path = self.file_path(project, relpath)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)

    def create_file(self, project: str, relpath: str, content: str = "") -> str:
        path = self.file_path(project, relpath)
        if os.path.exists(path):
            raise StorageError(f"File '{relpath}' already exists.")
        self.write_file(project, relpath, content)
        return relpath

    def rename_file(self, project: str, old_rel: str, new_rel: str) -> str:
        old_path = self.file_path(project, old_rel)
        new_path = self.file_path(project, new_rel)
        if not os.path.exists(old_path):
            raise StorageError(f"File '{old_rel}' does not exist.")
        if os.path.exists(new_path):
            raise StorageError(f"File '{new_rel}' already exists.")
        os.makedirs(os.path.dirname(new_path), exist_ok=True)
        os.rename(old_path, new_path)
        return new_rel

    def delete_file(self, project: str, relpath: str) -> None:
        path = self.file_path(project, relpath)
        if os.path.isfile(path):
            os.remove(path)

    # -- recent projects ----------------------------------------------------
    def get_recent(self) -> list:
        names = []
        if os.path.exists(self.recent_path):
            try:
                with open(self.recent_path, "r", encoding="utf-8") as f:
                    names = json.load(f)
            except (OSError, ValueError):
                names = []
        existing = set(self.list_projects())
        return [n for n in names if n in existing][:MAX_RECENT]

    def _save_recent(self, names: list) -> None:
        with open(self.recent_path, "w", encoding="utf-8") as f:
            json.dump(names[:MAX_RECENT], f, ensure_ascii=False)

    def touch_recent(self, name: str) -> None:
        names = [n for n in self.get_recent() if n != name]
        names.insert(0, name)
        self._save_recent(names)
