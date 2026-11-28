"""Sandboxed File System Explorer service."""

from __future__ import annotations

import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from backend.utils.security import resolve_sandbox_path
from backend.utils.validators import validate_safe_filename


def ensure_sandbox_initialized(sandbox_root: Path) -> None:
    sandbox_root.mkdir(parents=True, exist_ok=True)
    # Seed initial academic workspace files if completely empty
    if any(sandbox_root.iterdir()):
        return

    (sandbox_root / "documents").mkdir(exist_ok=True)
    (sandbox_root / "configs").mkdir(exist_ok=True)
    (sandbox_root / "logs").mkdir(exist_ok=True)
    (sandbox_root / "datasets").mkdir(exist_ok=True)

    (sandbox_root / "documents" / "README.txt").write_text(
        "NEXUS OS 2.0 Sandboxed File Explorer\n"
        "All file operations are strictly isolated to this sandbox directory.\n",
        encoding="utf-8",
    )
    (sandbox_root / "configs" / "scheduler_defaults.json").write_text(
        '{\n  "default_algorithm": "round_robin",\n  "quantum": 2\n}\n',
        encoding="utf-8",
    )
    (sandbox_root / "logs" / "sandbox_init.log").write_text(
        f"[{datetime.now(timezone.utc).isoformat()}] Sandbox directory initialized.\n",
        encoding="utf-8",
    )
    (sandbox_root / "datasets" / "sample_workload.csv").write_text(
        "pid,arrival,burst,priority\nP1,0,5,2\nP2,1,3,1\nP3,2,8,4\nP4,3,6,3\n",
        encoding="utf-8",
    )


def _entry_metadata(path: Path, sandbox_root: Path) -> dict[str, Any]:
    stat = path.stat()
    is_dir = path.is_dir()
    rel = path.relative_to(sandbox_root.resolve()).as_posix()
    return {
        "name": path.name,
        "path": "" if rel == "." else rel,
        "type": "folder" if is_dir else "file",
        "extension": "" if is_dir else path.suffix.lower().lstrip("."),
        "size_bytes": 0 if is_dir else int(stat.st_size),
        "modified_at": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
    }


def _directory_size(path: Path) -> tuple[int, int, int]:
    total_bytes = 0
    file_count = 0
    folder_count = 0
    for item in path.rglob("*"):
        if item.is_symlink():
            continue
        if item.is_dir():
            folder_count += 1
        elif item.is_file():
            file_count += 1
            try:
                total_bytes += item.stat().st_size
            except OSError:
                pass
    return total_bytes, file_count, folder_count


def list_directory(
    sandbox_root: Path, rel_path: str = "", search: str = ""
) -> dict[str, Any]:
    ensure_sandbox_initialized(sandbox_root)
    target = resolve_sandbox_path(sandbox_root, rel_path)
    if not target.exists():
        raise FileNotFoundError("Directory does not exist inside sandbox.")
    if not target.is_dir():
        raise NotADirectoryError("Requested path is not a directory.")

    entries: list[dict[str, Any]] = []
    if search.strip():
        needle = search.strip().lower()
        for item in target.rglob("*"):
            if item.is_symlink():
                continue
            if needle in item.name.lower():
                entries.append(_entry_metadata(item, sandbox_root))
    else:
        for item in target.iterdir():
            if item.is_symlink():
                continue
            entries.append(_entry_metadata(item, sandbox_root))

    entries.sort(key=lambda e: (0 if e["type"] == "folder" else 1, e["name"].lower()))

    sandbox_bytes, total_files, total_folders = _directory_size(sandbox_root.resolve())
    host_usage = shutil.disk_usage(sandbox_root.resolve())
    current_rel = target.relative_to(sandbox_root.resolve()).as_posix()

    return {
        "current_path": "" if current_rel == "." else current_rel,
        "entries": entries,
        "sandbox_stats": {
            "total_bytes": sandbox_bytes,
            "total_files": total_files,
            "total_folders": total_folders,
            "host_free_gb": round(host_usage.free / (1024 ** 3), 2),
            "host_total_gb": round(host_usage.total / (1024 ** 3), 2),
        },
    }


def read_file_preview(sandbox_root: Path, rel_path: str) -> dict[str, Any]:
    ensure_sandbox_initialized(sandbox_root)
    target = resolve_sandbox_path(sandbox_root, rel_path)
    if not target.exists() or not target.is_file():
        raise FileNotFoundError("File not found in sandbox.")
    if target.stat().st_size > 256 * 1024:
        raise ValueError("File exceeds 256 KB preview limit.")
    content = target.read_text(encoding="utf-8", errors="replace")
    meta = _entry_metadata(target, sandbox_root)
    meta["content"] = content
    return meta


def create_entry(
    sandbox_root: Path,
    parent_path: str,
    name: str,
    entry_type: str,
    content: str = "",
) -> dict[str, Any]:
    ensure_sandbox_initialized(sandbox_root)
    safe_name = validate_safe_filename(name)
    parent_dir = resolve_sandbox_path(sandbox_root, parent_path)
    if not parent_dir.exists() or not parent_dir.is_dir():
        raise FileNotFoundError("Parent folder does not exist inside sandbox.")

    target = (parent_dir / safe_name).resolve()
    if not target.is_relative_to(sandbox_root.resolve()):
        raise PermissionError("Access outside NEXUS sandbox is forbidden.")
    if target.exists():
        raise FileExistsError(f"'{safe_name}' already exists in this folder.")

    etype = entry_type.strip().lower()
    if etype == "folder":
        target.mkdir(parents=False, exist_ok=False)
    elif etype == "file":
        target.write_text(content or "", encoding="utf-8")
    else:
        raise ValueError("type must be 'file' or 'folder'.")

    return _entry_metadata(target, sandbox_root)


def rename_entry(
    sandbox_root: Path, rel_path: str, new_name: str
) -> dict[str, Any]:
    ensure_sandbox_initialized(sandbox_root)
    target = resolve_sandbox_path(sandbox_root, rel_path)
    root_resolved = sandbox_root.resolve()
    if target == root_resolved:
        raise PermissionError("Cannot rename the sandbox root directory.")
    if not target.exists():
        raise FileNotFoundError("Target file or folder does not exist.")

    safe_new = validate_safe_filename(new_name)
    dest = (target.parent / safe_new).resolve()
    if not dest.is_relative_to(root_resolved):
        raise PermissionError("Access outside NEXUS sandbox is forbidden.")
    if dest.exists():
        raise FileExistsError(f"'{safe_new}' already exists.")

    target.rename(dest)
    return _entry_metadata(dest, sandbox_root)


def delete_entry(sandbox_root: Path, rel_path: str) -> dict[str, str]:
    ensure_sandbox_initialized(sandbox_root)
    target = resolve_sandbox_path(sandbox_root, rel_path)
    root_resolved = sandbox_root.resolve()
    if target == root_resolved:
        raise PermissionError("Cannot delete the sandbox root directory.")
    if not target.exists():
        raise FileNotFoundError("File or folder does not exist.")

    name = target.name
    if target.is_dir():
        shutil.rmtree(target)
    else:
        target.unlink()
    return {"deleted": name, "path": rel_path}
