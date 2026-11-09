#!/usr/bin/env python3
"""Assemble and initialize a credential-free FuncSea application template."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import tempfile
from pathlib import Path
from typing import Any, Iterator, NamedTuple


SKILL_ROOT = Path(__file__).resolve().parents[1]
TEMPLATE_ENV = "FUNCTIONS_SEA_TEMPLATES_DIR"
TEMPLATES_ENV = "TEMPLATES_DIR"
DEFAULT_TEMPLATE_ROOT = Path("/app/templates/function_sea")
MARKER_RELATIVE = Path("app/.funcsea-template.json")
AUTH_ADAPTER_RELATIVE = Path("src/lib/auth.ts")
AUTH_ADAPTER_SOURCE = SKILL_ROOT / "assets" / "frontend" / AUTH_ADAPTER_RELATIVE
RUNTIME_COMPAT_RELATIVE = Path("src/lib/funcsea-runtime-compat.ts")
RUNTIME_COMPAT_SOURCE = SKILL_ROOT / "assets" / "frontend" / RUNTIME_COMPAT_RELATIVE
FRONTEND_ENTRY_RELATIVE = Path("src/main.tsx")
RUNTIME_COMPAT_IMPORT = "import './lib/funcsea-runtime-compat';"
ALLOWED_FULL_ENTRIES = {
    ".MGXEnv.json",
    ".atoms",
    ".git",
    ".gitignore",
    ".gitattributes",
    "run.log",
    "storage",
    "uploads",
}
_TRANSIENT_DIR_NAMES = {"__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", "node_modules"}
_TRANSIENT_FILE_SUFFIXES = {".pyc", ".pyo"}
REQUIRED_FILES = (
    "app/frontend/template_config.json",
    "app/frontend/src/lib/auth.ts",
    "app/.mgx/config.yaml",
    "app/backend/main.py",
    "app/backend/README.md",
    "app/backend/core/config.py",
    "app/backend/routers/auth.py",
    "app/start_app_v2.sh",
)
_PACKAGE_NAME = re.compile(r"^([A-Za-z0-9_.-]+)")
_RELATIVE_IMPORT = re.compile(r"(?:from\s+|import\s*)[\"'](\.[^\"']+)[\"']")
_FRONTEND_INJECTION_TARGETS = {
    "imports": (Path("src/App.tsx"), "MODULE_IMPORTS_END"),
    "routes": (Path("src/App.tsx"), "MODULE_ROUTES_END"),
    "providers": (Path("src/App.tsx"), "MODULE_PROVIDERS_END"),
    "index_imports": (Path("src/pages/Index.tsx"), "MODULE_IMPORTS_END"),
    "hooks": (Path("src/pages/Index.tsx"), "MODULE_HOOKS_END"),
    "header": (Path("src/pages/Index.tsx"), "MODULE_HEADER_END"),
    "content": (Path("src/pages/Index.tsx"), "MODULE_CONTENT_END"),
}


class InitError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


class TemplateSource(NamedTuple):
    """Resolved view of the external FuncSea template source."""

    root: Path
    metadata: dict[str, Any]
    modules: tuple[str, ...]
    style: str

    def module_root(self, module: str, side: str) -> Path:
        return _module_root(self.root, module, side, self.style)

    def iter_manifests(self, side: str) -> Iterator["ModuleManifest"]:
        """Yield module metadata in the resolved order, skipping unsupported sides."""
        for module in self.modules:
            module_dir = self.root / "modules" / module
            module_root = self.module_root(module, side)
            manifest_path = module_root / "manifest.json"
            if not manifest_path.exists():
                continue
            yield ModuleManifest(module, module_dir, module_root, _load_manifest(manifest_path))


class ModuleManifest(NamedTuple):
    """A module manifest together with its source locations."""

    name: str
    directory: Path
    root: Path
    manifest: dict[str, Any]


def _json_result(payload: dict[str, Any], exit_code: int = 0) -> int:
    print(json.dumps(payload, ensure_ascii=False, sort_keys=True))
    return exit_code


def _fail(error: InitError, workspace: Path | None = None) -> int:
    payload: dict[str, Any] = {"ok": False, "error_code": error.code, "message": str(error)}
    if workspace is not None:
        payload["workspace"] = str(workspace)
    return _json_result(payload, 1)


def _read_json(path: Path, code: str) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise InitError(code, f"Cannot read template metadata: {path}") from exc
    if not isinstance(value, dict):
        raise InitError(code, f"Template metadata must be an object: {path}")
    return value


def _safe_relative(raw: Any, description: str) -> Path:
    path = Path(str(raw))
    if path.is_absolute() or ".." in path.parts:
        raise InitError("TEMPLATE_SOURCE_INVALID", f"Invalid {description}: {raw}")
    return path


def _safe_module_name(raw: Any) -> str:
    path = _safe_relative(raw, "module name")
    if len(path.parts) != 1 or path.name in {"", "."}:
        raise InitError("TEMPLATE_SOURCE_INVALID", f"Invalid module name: {raw}")
    return path.name


def _assert_source_file(path: Path, description: str) -> None:
    if path.is_symlink() or not path.is_file():
        raise InitError("TEMPLATE_SOURCE_INVALID", f"Missing or symlinked {description}: {path}")


def _assert_source_dir(path: Path, description: str) -> None:
    if path.is_symlink() or not path.is_dir():
        raise InitError("TEMPLATE_SOURCE_INVALID", f"Missing or symlinked {description}: {path}")


def _source_digest(root: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(root.rglob("*")):
        relative_path = path.relative_to(root)
        if any(part in _TRANSIENT_DIR_NAMES for part in relative_path.parts) or path.suffix in _TRANSIENT_FILE_SUFFIXES:
            continue
        if path.is_symlink():
            raise InitError("TEMPLATE_SOURCE_INVALID", f"Template source contains a symlink: {path}")
        if not path.is_file():
            continue
        relative = relative_path.as_posix()
        digest.update(relative.encode("utf-8"))
        digest.update(b"\0")
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
    return digest.hexdigest()


def _funcsea_template_root(parent_or_root: str) -> Path:
    path = Path(parent_or_root)
    return path if path.name == "function_sea" else path / "function_sea"


def _resolve_template_source() -> TemplateSource:
    raw_root = os.environ.get(TEMPLATE_ENV, "").strip()
    if not raw_root:
        template_root = (
            os.environ.get(TEMPLATES_ENV, "").strip()
            or os.environ.get("TEMPLATE_ROOT", "").strip()
        )
        default_root = _funcsea_template_root(template_root) if template_root else DEFAULT_TEMPLATE_ROOT
        if not default_root.exists():
            raise InitError(
                "TEMPLATE_SOURCE_UNAVAILABLE",
                f"{TEMPLATE_ENV} is not set and the default template root is unavailable: {default_root}",
            )
        raw_root = str(default_root)
    root = Path(raw_root).expanduser()
    if not root.is_absolute():
        raise InitError("TEMPLATE_SOURCE_INVALID", f"{TEMPLATE_ENV} must be an absolute path")
    if root.is_symlink():
        root = root.resolve()
    _assert_source_dir(root, "FuncSea template root")

    base_root = root / "templates" / "base"
    general_manifest_path = root / "templates" / "general" / "manifest.json"
    modules_root = root / "modules"
    _assert_source_dir(base_root, "base template")
    _assert_source_dir(modules_root, "module directory")
    _assert_source_file(general_manifest_path, "general manifest")

    general = _read_json(general_manifest_path, "TEMPLATE_SOURCE_INVALID")
    base_name = str(general.get("base") or "base")
    if base_name != "base":
        raise InitError("TEMPLATE_SOURCE_INVALID", f"Unsupported base template: {base_name}")
    modules = general.get("modules")
    if not isinstance(modules, list) or not all(isinstance(item, str) and item for item in modules):
        raise InitError("TEMPLATE_SOURCE_INVALID", "general manifest modules must be a list of names")

    template_config_path = root / "template_config.json"
    template_config = _read_json(template_config_path, "TEMPLATE_SOURCE_INVALID") if template_config_path.is_file() else {}
    digest = _source_digest(root)
    version = str(template_config.get("version") or f"source-{digest[:12]}")
    revision = os.environ.get("FUNCTIONS_SEA_TEMPLATE_REVISION", "").strip()
    source = f"mgx_template:{revision or digest[:12]}"
    meta = {
        "name": "funcsea",
        "version": version,
        "source": source,
        "required_files": list(REQUIRED_FILES),
    }
    return TemplateSource(
        root=root,
        metadata=meta,
        modules=tuple(modules),
        style=str(os.environ.get("FUNCSEA_TEMPLATE_STYLE", "default") or "default"),
    )


def _resolve_workspace(raw: str) -> Path:
    path = Path(raw).expanduser()
    if not path.is_absolute():
        raise InitError("INVALID_WORKSPACE", "--workspace must be an absolute path")
    if path == Path(path.anchor):
        raise InitError("INVALID_WORKSPACE", "Refusing to initialize the filesystem root")
    if path.exists() and path.is_symlink():
        raise InitError("INVALID_WORKSPACE", "Workspace must not be a symlink")
    path = path.resolve()
    try:
        skill_relative = SKILL_ROOT.relative_to(path)
    except ValueError:
        skill_relative = None
    expected_deployment = Path(".atoms/skills/funcsea-backend")
    if path == SKILL_ROOT or (skill_relative is not None and skill_relative != expected_deployment):
        raise InitError("INVALID_WORKSPACE", "Workspace cannot contain the Skill source directory")
    return path


def _assert_no_symlink(root: Path, relative: Path) -> None:
    current = root
    for part in relative.parts:
        current /= part
        if current.is_symlink():
            raise InitError("INVALID_WORKSPACE", f"Refusing to write through symlink: {current}")


def _is_complete_funcsea_project(workspace: Path, meta: dict[str, Any]) -> bool:
    return all((workspace / Path(item)).is_file() for item in meta["required_files"])


def _read_marker(marker: Path) -> dict[str, Any] | None:
    if not marker.exists():
        return None
    if marker.is_symlink():
        raise InitError("INVALID_WORKSPACE", f"Template marker is a symlink: {marker}")
    try:
        value = json.loads(marker.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise InitError("TEMPLATE_MARKER_INVALID", f"Cannot read {marker}") from exc
    if not isinstance(value, dict) or value.get("name") != "funcsea":
        raise InitError("TEMPLATE_CONFLICT", f"Existing marker is not a FuncSea template: {marker}")
    return value


def _success(workspace: Path, meta: dict[str, Any], mode: str, status: str) -> dict[str, Any]:
    return {
        "ok": True,
        "status": status,
        "mode": mode,
        "workspace": str(workspace),
        "template_version": meta["version"],
        "next_workdir": str(workspace / "app" / "frontend"),
    }


def _write_marker(path: Path, meta: dict[str, Any], mode: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"name": meta["name"], "version": meta["version"], "mode": mode, "source": meta["source"]}
    temporary = path.with_name(f".{path.name}.tmp-{os.getpid()}")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def _validate_existing_marker(workspace: Path, marker: dict[str, Any], meta: dict[str, Any], mode: str) -> dict[str, Any]:
    if marker.get("version") != meta["version"]:
        # Projects created by the previous Skill snapshot can be safely adopted once
        # their files are complete. Arbitrary marker versions remain a hard conflict.
        if not str(marker.get("source", "")).startswith("mgx_template:") or not _is_complete_funcsea_project(workspace, meta):
            raise InitError("VERSION_MISMATCH", "A different FuncSea template version is already installed")
        _write_marker(workspace / MARKER_RELATIVE, meta, str(marker.get("mode") or mode))
    if not _is_complete_funcsea_project(workspace, meta):
        raise InitError("TEMPLATE_CONFLICT", "The existing FuncSea template is incomplete")
    return _success(workspace, meta, str(marker.get("mode") or mode), "already_initialized")


def _validate_frontend(workspace: Path) -> None:
    _assert_no_symlink(workspace, Path("app/frontend"))
    frontend = workspace / "app" / "frontend"
    config = frontend / "template_config.json"
    if not config.is_file() or config.is_symlink():
        raise InitError("UNSUPPORTED_FRONTEND", "backend-only requires app/frontend/template_config.json")
    try:
        data = json.loads(config.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise InitError("UNSUPPORTED_FRONTEND", f"Cannot read frontend template metadata: {config}") from exc
    framework = str(data.get("framework", "")).lower()
    if not framework.startswith("react"):
        raise InitError("UNSUPPORTED_FRONTEND", "backend-only requires a React frontend template")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _load_manifest(path: Path) -> dict[str, Any]:
    _assert_source_file(path, "module manifest")
    return _read_json(path, "TEMPLATE_SOURCE_INVALID")


def _module_order(root: Path, requested: list[str]) -> list[str]:
    modules_root = root / "modules"
    ordered: list[str] = []
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(name: str) -> None:
        if name in visited:
            return
        if name in visiting:
            raise InitError("TEMPLATE_SOURCE_INVALID", f"Circular module dependency: {name}")
        module_dir = modules_root / name
        _assert_source_dir(module_dir, f"module {name}")
        visiting.add(name)
        dependency_file = module_dir / "dependencies.json"
        if dependency_file.exists():
            dependencies = _read_json(dependency_file, "TEMPLATE_SOURCE_INVALID").get("modules", [])
            if not isinstance(dependencies, list) or not all(isinstance(item, str) for item in dependencies):
                raise InitError("TEMPLATE_SOURCE_INVALID", f"Invalid dependencies for module {name}")
            for dependency in dependencies:
                visit(_safe_module_name(dependency))
        visiting.remove(name)
        visited.add(name)
        ordered.append(name)

    for module in requested:
        visit(_safe_module_name(module))
    return ordered


def _module_root(root: Path, module: str, side: str, style: str = "default") -> Path:
    base = root / "modules" / module / side
    if side == "frontend":
        styled = base / style
        return styled if styled.is_dir() else base / "default"
    return base


def _manifest_file_paths(
    manifest: dict[str, Any],
    source_root: Path,
    target_root: Path,
    field: str = "files",
) -> list[tuple[Path, Path]]:
    files = manifest.get(field, {}) or {}
    if not isinstance(files, dict):
        raise InitError("TEMPLATE_SOURCE_INVALID", f"Module manifest {field} must be an object")
    pairs: list[tuple[Path, Path]] = []
    for directory, names in files.items():
        if not isinstance(names, list) or not all(isinstance(name, str) for name in names):
            raise InitError("TEMPLATE_SOURCE_INVALID", "Module manifest file lists are invalid")
        relative_dir = _safe_relative(directory, f"{field} directory")
        for name in names:
            relative = _safe_relative(name, f"{field} file")
            source = source_root / relative_dir / relative
            target = target_root / relative_dir / relative
            _assert_source_file(source, "module file")
            pairs.append((source, target))
    return pairs


def _resolve_module_import(source_root: Path, source_file: Path, raw_import: str) -> Path | None:
    candidate = Path(os.path.normpath(str(source_file.parent / raw_import)))
    try:
        candidate.relative_to(source_root)
    except ValueError:
        return None
    candidates = [candidate]
    if not candidate.suffix:
        candidates.extend(candidate.with_suffix(suffix) for suffix in (".tsx", ".ts", ".jsx", ".js"))
        candidates.extend(candidate / f"index{suffix}" for suffix in (".tsx", ".ts", ".jsx", ".js"))
    return next((path for path in candidates if path.is_file() and not path.is_symlink()), None)


def _frontend_module_file_paths(manifest: dict[str, Any], source_root: Path) -> list[tuple[Path, Path]]:
    pairs = _manifest_file_paths(manifest, source_root, source_root)
    seen = {source for source, _ in pairs}
    pending = list(seen)
    injection_targets = [
        (_FRONTEND_INJECTION_TARGETS[name][0], lines)
        for name, lines in (manifest.get("injections", {}) or {}).items()
        if name in _FRONTEND_INJECTION_TARGETS
    ]
    for relative, lines in injection_targets:
        if not isinstance(lines, list):
            continue
        injection_file = source_root / relative
        for line in lines:
            for raw_import in _RELATIVE_IMPORT.findall(line):
                imported = _resolve_module_import(source_root, injection_file, raw_import)
                if imported is not None and imported not in seen:
                    seen.add(imported)
                    pending.append(imported)
    file_injections = manifest.get("file_injections", {}) or {}
    if isinstance(file_injections, dict):
        for raw_path, sections in file_injections.items():
            if not isinstance(sections, dict):
                continue
            injection_file = source_root / _safe_relative(raw_path, "frontend injected file")
            for lines in sections.values():
                if not isinstance(lines, list):
                    continue
                for line in lines:
                    for raw_import in _RELATIVE_IMPORT.findall(line):
                        imported = _resolve_module_import(source_root, injection_file, raw_import)
                        if imported is not None and imported not in seen:
                            seen.add(imported)
                            pending.append(imported)

    while pending:
        source_file = pending.pop()
        try:
            imports = _RELATIVE_IMPORT.findall(source_file.read_text(encoding="utf-8"))
        except OSError as exc:
            raise InitError("TEMPLATE_SOURCE_INVALID", f"Cannot read frontend module file: {source_file}") from exc
        for raw_import in imports:
            imported = _resolve_module_import(source_root, source_file, raw_import)
            if imported is not None and imported not in seen:
                seen.add(imported)
                pending.append(imported)

    return [(source, source.relative_to(source_root)) for source in sorted(seen)]


def _copy_file(source: Path, target: Path) -> None:
    _assert_source_file(source, "template file")
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)


def _copy_tree(source: Path, target: Path, *, skip_skills_docs: bool = False) -> None:
    _assert_source_dir(source, "template directory")
    for path in sorted(source.rglob("*")):
        relative = path.relative_to(source)
        if any(part in _TRANSIENT_DIR_NAMES for part in relative.parts) or path.suffix in _TRANSIENT_FILE_SUFFIXES:
            continue
        if path.is_symlink():
            raise InitError("TEMPLATE_SOURCE_INVALID", f"Template source contains a symlink: {path}")
        if skip_skills_docs and "skills_docs" in relative.parts:
            continue
        destination = target / relative
        if path.is_dir():
            destination.mkdir(parents=True, exist_ok=True)
        else:
            _copy_file(path, destination)


def _package_name(requirement: str) -> str:
    match = _PACKAGE_NAME.match(requirement.strip())
    return (match.group(1) if match else requirement.strip()).lower().replace("_", "-")


def _merge_requirements(backend_dir: Path, module_dir: Path, manifest: dict[str, Any]) -> None:
    requirements: list[str] = []
    for item in manifest.get("dependencies", []) or []:
        if isinstance(item, str) and item.strip():
            requirements.append(item.strip())
    module_requirements = module_dir / "backend" / "requirements.txt"
    if module_requirements.is_file():
        requirements.extend(
            line.strip()
            for line in module_requirements.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.lstrip().startswith("#")
        )
    if not requirements:
        return
    for filename in ("requirements.txt", "requirements.default"):
        target = backend_dir / filename
        if not target.is_file():
            raise InitError("TEMPLATE_SOURCE_INVALID", f"Base backend is missing {filename}")
        content = target.read_text(encoding="utf-8")
        existing = {_package_name(line) for line in content.splitlines() if line.strip() and not line.lstrip().startswith("#")}
        additions: list[str] = []
        for requirement in requirements:
            if _package_name(requirement) not in existing:
                existing.add(_package_name(requirement))
                additions.append(requirement)
        if additions:
            suffix = f"\n# {manifest.get('name', module_dir.name)} module dependencies\n" + "\n".join(additions) + "\n"
            target.write_text(content.rstrip() + suffix, encoding="utf-8")


def _insert_before_marker(content: str, marker: str, lines: Any, description: str) -> str:
    if not lines:
        return content
    if not isinstance(lines, list) or not all(isinstance(line, str) for line in lines):
        raise InitError("TEMPLATE_SOURCE_INVALID", f"Invalid {description} injection")
    marker_index = content.find(marker)
    if marker_index < 0:
        raise InitError("TEMPLATE_SOURCE_INVALID", f"Missing injection marker: {marker}")
    line_start = content.rfind("\n", 0, marker_index) + 1
    line_prefix = content[line_start:marker_index]
    indentation = line_prefix[: len(line_prefix) - len(line_prefix.lstrip(" \t"))]
    insertion = "".join(f"{indentation}{line}\n" for line in lines)
    previous = content[max(0, line_start - len(insertion)) : line_start]
    if insertion and previous != insertion:
        content = content[:line_start] + insertion + content[line_start:]
    return content


def _inject_sections(content: str, injections: dict[str, Any]) -> str:
    if not injections:
        return content
    for section in ("imports", "startup", "shutdown", "routers"):
        content = _insert_before_marker(
            content,
            f"# MODULE_{section.upper()}_END",
            injections.get(section, []),
            section,
        )
    return content


def _apply_injections(backend_dir: Path, manifest: dict[str, Any]) -> None:
    main_path = backend_dir / "main.py"
    main_path.write_text(_inject_sections(main_path.read_text(encoding="utf-8"), manifest.get("injections", {})), encoding="utf-8")
    file_injections = manifest.get("file_injections", {}) or {}
    if not isinstance(file_injections, dict):
        raise InitError("TEMPLATE_SOURCE_INVALID", "file_injections must be an object")
    for raw_path, injections in file_injections.items():
        relative = _safe_relative(raw_path, "injected file")
        target = backend_dir / relative
        if not target.is_file():
            raise InitError("TEMPLATE_SOURCE_INVALID", f"Injected file is missing: {target}")
        target.write_text(_inject_sections(target.read_text(encoding="utf-8"), injections), encoding="utf-8")


def _apply_frontend_injections(frontend_dir: Path, manifest: dict[str, Any]) -> None:
    injections = manifest.get("injections", {}) or {}
    if not isinstance(injections, dict):
        raise InitError("TEMPLATE_SOURCE_INVALID", "Frontend injections must be an object")

    for name, lines in injections.items():
        target_info = _FRONTEND_INJECTION_TARGETS.get(name)
        if target_info is None:
            raise InitError("TEMPLATE_SOURCE_INVALID", f"Unsupported frontend injection: {name}")
        relative, marker = target_info
        target = frontend_dir / relative
        if not target.is_file() or target.is_symlink():
            raise InitError("TEMPLATE_SOURCE_INVALID", f"Frontend injection target is missing: {target}")
        content = target.read_text(encoding="utf-8")
        if name == "providers":
            if not isinstance(lines, list) or not all(isinstance(line, str) for line in lines):
                raise InitError("TEMPLATE_SOURCE_INVALID", "Invalid providers injection")
            if lines:
                content = _insert_before_marker(content, marker, [lines[0]], name)
            if len(lines) > 1:
                content = _insert_before_marker(content, "MODULE_PROVIDERS_CLOSE", [lines[-1]], name)
            if len(lines) > 2:
                content = _insert_before_marker(content, marker, lines[1:-1], name)
        else:
            content = _insert_before_marker(content, marker, lines, name)
        target.write_text(content, encoding="utf-8")

    file_injections = manifest.get("file_injections", {}) or {}
    if not isinstance(file_injections, dict):
        raise InitError("TEMPLATE_SOURCE_INVALID", "Frontend file_injections must be an object")
    for raw_path, sections in file_injections.items():
        relative = _safe_relative(raw_path, "frontend injected file")
        target = frontend_dir / relative
        if not target.is_file() or target.is_symlink():
            raise InitError("TEMPLATE_SOURCE_INVALID", f"Frontend injected file is missing: {target}")
        if not isinstance(sections, dict):
            raise InitError("TEMPLATE_SOURCE_INVALID", f"Invalid frontend file injections: {raw_path}")
        content = target.read_text(encoding="utf-8")
        for section, lines in sections.items():
            marker = f"MODULE_{str(section).upper()}_END"
            content = _insert_before_marker(content, marker, lines, section)
        target.write_text(content, encoding="utf-8")


def _normalize_backend_readme(backend_dir: Path) -> None:
    readme = backend_dir / "README.md"
    if not readme.is_file():
        return
    readme.write_text(
        """# FuncSea Backend

This directory is the backend of a FuncSea App. Resource provisioning and generated database files are owned by the FuncSea MCP.

## Workflow

1. Read `.atoms/skills/funcsea-backend/references/backend-resources.md`.
2. Call `funcsea:status`; if the state is not `READY`, call `funcsea:initialize` and check again.
3. After `READY`, use the database and object-storage MCP tools.
4. Implement application behavior in `routers/`, `services/`, and `schemas/`.

## Project files

- `models/`, `alembic/`: generated and maintained by the MCP; inspect them, but do not rewrite them casually.
- `core/`, `main.py`, `lambda_handler.py`: protected framework files.
- `routers/`, `services/`, `schemas/`: application backend code.
- Do not create a second user/authentication table for the built-in FuncSea users.

## Development references

- Frontend SDK: `.atoms/skills/funcsea-backend/references/web_sdk.md`
- Custom APIs and payments: `.atoms/skills/funcsea-backend/references/custom_api.md`
- AI capabilities: `.atoms/skills/funcsea-backend/references/ai_capability.md`
- Object storage: `.atoms/skills/funcsea-backend/references/object_storage.md`

## Run

- From `app`, use `./start_app_v2.sh --local` for local startup.
- From `app/frontend`, use the existing package scripts for frontend checks.
""",
        encoding="utf-8",
    )


def _assemble_backend(source: TemplateSource, project_backend: Path) -> None:
    base_backend = source.root / "templates" / "base" / "backend"
    _copy_tree(base_backend, project_backend, skip_skills_docs=True)
    for module in source.iter_manifests("backend"):
        for source_file, target_file in _manifest_file_paths(
            module.manifest, module.root, project_backend
        ):
            _copy_file(source_file, target_file)
        _merge_requirements(project_backend, module.directory, module.manifest)
        _apply_injections(project_backend, module.manifest)
    _normalize_backend_readme(project_backend)


def _assemble_frontend(source: TemplateSource, project_frontend: Path) -> None:
    base_frontend = source.root / "templates" / "base" / "frontend"
    _copy_tree(base_frontend, project_frontend)
    for module in source.iter_manifests("frontend"):
        for source_file, target_file in _manifest_file_paths(
            module.manifest, base_frontend, project_frontend, "base_files"
        ):
            _copy_file(source_file, target_file)
        for source_file, relative in _frontend_module_file_paths(module.manifest, module.root):
            _copy_file(source_file, project_frontend / relative)
        _apply_frontend_injections(project_frontend, module.manifest)
    _apply_auth_adapter(project_frontend, base_frontend=base_frontend)
    _apply_runtime_compat(project_frontend)


def _apply_auth_adapter(frontend_dir: Path, *, base_frontend: Path, existing_frontend: Path | None = None) -> None:
    """Install the SDK-backed auth adapter without changing the template source."""
    _assert_source_file(AUTH_ADAPTER_SOURCE, "FuncSea auth adapter")
    target = frontend_dir / AUTH_ADAPTER_RELATIVE
    existing = None
    if existing_frontend is not None:
        _assert_no_symlink(existing_frontend, AUTH_ADAPTER_RELATIVE)
        existing = existing_frontend / AUTH_ADAPTER_RELATIVE
        if existing.exists() or existing.is_symlink():
            if existing.is_symlink() or not existing.is_file():
                raise InitError("TEMPLATE_CONFLICT", f"Frontend auth adapter is not a file: {existing}")
    if existing is None or not existing.exists():
        _assert_no_symlink(frontend_dir, AUTH_ADAPTER_RELATIVE)
        _copy_file(AUTH_ADAPTER_SOURCE, target)
    if existing_frontend is None:
        return

    api_relative = Path("src/lib/api.ts")
    _assert_no_symlink(existing_frontend, api_relative)
    existing_api = existing_frontend / api_relative
    if not existing_api.exists():
        _copy_file(base_frontend / api_relative, frontend_dir / api_relative)
    elif not existing_api.is_file():
        raise InitError("TEMPLATE_CONFLICT", f"Frontend SDK client is not a file: {existing_api}")

    _assert_no_symlink(existing_frontend, Path("package.json"))
    package = _read_json(existing_frontend / "package.json", "UNSUPPORTED_FRONTEND")
    sdk = "@metagptx/web-sdk"
    if sdk not in package.get("dependencies", {}) and sdk not in package.get("devDependencies", {}):
        base_package = _read_json(base_frontend / "package.json", "TEMPLATE_SOURCE_INVALID")
        package.setdefault("dependencies", {})[sdk] = base_package["dependencies"][sdk]
        (frontend_dir / "package.json").write_text(json.dumps(package, indent=2) + "\n", encoding="utf-8")


def _apply_runtime_compat(frontend_dir: Path, *, existing_frontend: Path | None = None) -> None:
    """Install the HTTP Preview compatibility layer and import it before the app."""
    _assert_source_file(RUNTIME_COMPAT_SOURCE, "FuncSea runtime compatibility layer")
    entry = frontend_dir / FRONTEND_ENTRY_RELATIVE
    target = frontend_dir / RUNTIME_COMPAT_RELATIVE

    if existing_frontend is not None:
        existing_entry = existing_frontend / FRONTEND_ENTRY_RELATIVE
        if existing_entry.is_symlink() or not existing_entry.is_file():
            raise InitError("UNSUPPORTED_FRONTEND", f"Missing frontend entry: {existing_entry}")
        _copy_file(existing_entry, entry)

        existing_target = existing_frontend / RUNTIME_COMPAT_RELATIVE
        if existing_target.exists() or existing_target.is_symlink():
            if existing_target.is_symlink() or not existing_target.is_file():
                raise InitError("TEMPLATE_CONFLICT", f"Runtime compatibility path is not a file: {existing_target}")
            if _sha256(existing_target) != _sha256(RUNTIME_COMPAT_SOURCE):
                raise InitError("TEMPLATE_CONFLICT", f"Runtime compatibility file already differs: {existing_target}")

    if entry.is_symlink() or not entry.is_file():
        raise InitError("TEMPLATE_SOURCE_INVALID", f"Missing frontend entry: {entry}")
    _assert_no_symlink(frontend_dir, RUNTIME_COMPAT_RELATIVE)
    _copy_file(RUNTIME_COMPAT_SOURCE, target)

    source = entry.read_text(encoding="utf-8")
    if RUNTIME_COMPAT_IMPORT not in source.splitlines():
        entry.write_text(f"{RUNTIME_COMPAT_IMPORT}\n{source}", encoding="utf-8")


def _assemble_frontend_overlay(
    source: TemplateSource,
    workspace: Path,
    stage_frontend: Path,
) -> list[Path]:
    target_frontend = workspace / "app" / "frontend"
    base_frontend = source.root / "templates" / "base" / "frontend"
    managed_sources: dict[Path, Path] = {}
    for module in source.iter_manifests("frontend"):
        source_root = module.root
        manifest = module.manifest
        files = [
            (source_file, source_file.relative_to(base_frontend))
            for source_file, _ in _manifest_file_paths(manifest, base_frontend, stage_frontend, "base_files")
        ]
        # Incremental migration adds support files, not the template's page injections
        # or the demo components referenced only by those injections.
        files.extend(_frontend_module_file_paths({"files": manifest.get("files", {})}, source_root))
        for source_file, relative in files:
            if relative == AUTH_ADAPTER_RELATIVE:
                continue
            _assert_no_symlink(target_frontend, relative)

            existing = target_frontend / relative
            if existing.exists():
                if not existing.is_file():
                    raise InitError("TEMPLATE_CONFLICT", f"Frontend integration target is not a file: {existing}")
                continue

            previous = managed_sources.get(relative)
            if previous is not None and _sha256(previous) != _sha256(source_file):
                raise InitError("TEMPLATE_SOURCE_INVALID", f"Conflicting frontend module files: {relative}")
            managed_sources[relative] = source_file
            _copy_file(source_file, stage_frontend / relative)

    _apply_auth_adapter(stage_frontend, base_frontend=base_frontend, existing_frontend=target_frontend)
    _apply_runtime_compat(stage_frontend, existing_frontend=target_frontend)

    changes: list[Path] = []
    for path in sorted(stage_frontend.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(stage_frontend)
        target = target_frontend / relative
        if not target.is_file() or _sha256(path) != _sha256(target):
            changes.append(relative)
    return changes


def _stage_full(source: TemplateSource, workspace: Path, mode: str) -> Path:
    stage = Path(tempfile.mkdtemp(prefix=".funcsea-template-", dir=workspace))
    try:
        project = stage / "project"
        app = project / "app"
        _copy_file(source.root / ".gitignore", project / ".gitignore")
        _copy_file(source.root / "templates" / "general" / "wiki.md", project / ".wiki.md")
        _copy_file(source.root / "templates" / "base" / "start_app_v2.sh", app / "start_app_v2.sh")
        shutil.copymode(source.root / "templates" / "base" / "start_app_v2.sh", app / "start_app_v2.sh")
        _copy_tree(source.root / "templates" / "base" / ".mgx", app / ".mgx")
        _assemble_backend(source, app / "backend")
        _assemble_frontend(source, app / "frontend")
        _write_marker(app / MARKER_RELATIVE.relative_to("app"), source.metadata, mode)
        return stage
    except Exception:
        shutil.rmtree(stage, ignore_errors=True)
        raise


def _stage_backend_only(
    source: TemplateSource,
    workspace: Path,
    mode: str,
) -> tuple[Path, list[Path]]:
    stage = Path(tempfile.mkdtemp(prefix=".funcsea-template-", dir=workspace))
    try:
        app = stage / "app"
        _copy_file(source.root / "templates" / "base" / "start_app_v2.sh", app / "start_app_v2.sh")
        shutil.copymode(source.root / "templates" / "base" / "start_app_v2.sh", app / "start_app_v2.sh")
        _copy_tree(source.root / "templates" / "base" / ".mgx", app / ".mgx")
        _assemble_backend(source, app / "backend")
        changes = _assemble_frontend_overlay(source, workspace, app / "frontend")
        _write_marker(app / MARKER_RELATIVE.relative_to("app"), source.metadata, mode)
        return stage, changes
    except Exception:
        shutil.rmtree(stage, ignore_errors=True)
        raise


def _remove_path(path: Path) -> None:
    if path.is_dir() and not path.is_symlink():
        shutil.rmtree(path)
    else:
        path.unlink(missing_ok=True)


def _publish_transaction(workspace: Path, operations: list[tuple[Path, Path]]) -> None:
    backup = Path(tempfile.mkdtemp(prefix=".funcsea-backup-", dir=workspace))
    installed: list[Path] = []
    backups: list[tuple[Path, Path]] = []
    try:
        for index, (source, target) in enumerate(operations):
            _assert_no_symlink(workspace, target.relative_to(workspace))
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists() or target.is_symlink():
                backup_target = backup / str(index)
                backup_target.parent.mkdir(parents=True, exist_ok=True)
                os.replace(target, backup_target)
                backups.append((backup_target, target))
            os.replace(source, target)
            installed.append(target)
    except Exception:
        for target in reversed(installed):
            _remove_path(target)
        for backup_target, target in reversed(backups):
            target.parent.mkdir(parents=True, exist_ok=True)
            os.replace(backup_target, target)
        raise
    finally:
        shutil.rmtree(backup, ignore_errors=True)


def _publish_full(workspace: Path, stage: Path) -> None:
    source = stage / "project"
    operations: list[tuple[Path, Path]] = []
    for name in (".gitignore", ".wiki.md", "app"):
        target = workspace / name
        if target.exists() or target.is_symlink():
            if name == ".gitignore":
                continue
            raise InitError("TEMPLATE_CONFLICT", f"Target already exists: {target}")
        operations.append((source / name, target))
    _publish_transaction(workspace, operations)


def _publish_backend_only(workspace: Path, stage: Path, changes: list[Path]) -> None:
    app_source = stage / "app"
    app_target = workspace / "app"
    backend_target = app_target / "backend"
    mgx_target = app_target / ".mgx"
    start_target = app_target / "start_app_v2.sh"
    operations: list[tuple[Path, Path]] = []
    for target in (backend_target, mgx_target, start_target):
        if target in (backend_target, mgx_target) and target.is_dir() and not any(target.iterdir()):
            continue
        if target.exists() or target.is_symlink():
            raise InitError("TEMPLATE_CONFLICT", f"Target already exists: {target}")
    operations.extend(
        [
            (app_source / "backend", backend_target),
            (app_source / ".mgx", mgx_target),
            (app_source / "start_app_v2.sh", start_target),
        ]
    )
    operations.extend((app_source / "frontend" / relative, app_target / "frontend" / relative) for relative in changes)
    operations.append((app_source / MARKER_RELATIVE.relative_to("app"), workspace / MARKER_RELATIVE))
    _publish_transaction(workspace, operations)


def initialize(workspace: Path, mode: str) -> dict[str, Any]:
    source = _resolve_template_source()
    workspace.mkdir(parents=True, exist_ok=True)
    source = source._replace(modules=tuple(_module_order(source.root, list(source.modules))))
    marker_path = workspace / MARKER_RELATIVE
    _assert_no_symlink(workspace, MARKER_RELATIVE)
    marker = _read_marker(marker_path)
    if marker is not None:
        return _validate_existing_marker(workspace, marker, source.metadata, mode)

    if mode == "backend-only":
        _validate_frontend(workspace)
        if _is_complete_funcsea_project(workspace, source.metadata):
            _write_marker(marker_path, source.metadata, mode)
            return _success(workspace, source.metadata, mode, "adopted")
        backend = workspace / "app" / "backend"
        if backend.exists() and any(backend.iterdir()):
            raise InitError("TEMPLATE_CONFLICT", "app/backend already contains files")
        stage, changes = _stage_backend_only(source, workspace, mode)
        try:
            _publish_backend_only(workspace, stage, changes)
        finally:
            shutil.rmtree(stage, ignore_errors=True)
        return _success(workspace, source.metadata, mode, "initialized")

    if _is_complete_funcsea_project(workspace, source.metadata):
        _write_marker(marker_path, source.metadata, mode)
        return _success(workspace, source.metadata, mode, "adopted")

    entries = {entry.name for entry in workspace.iterdir() if not entry.name.startswith(".funcsea-template-")}
    unexpected = entries - ALLOWED_FULL_ENTRIES
    if unexpected:
        raise InitError("WORKSPACE_NOT_EMPTY", f"full mode requires an empty workspace; found: {sorted(unexpected)}")
    for relative in (Path(".gitignore"), Path(".wiki.md"), Path("app")):
        _assert_no_symlink(workspace, relative)
    stage = _stage_full(source, workspace, mode)
    try:
        _publish_full(workspace, stage)
    finally:
        shutil.rmtree(stage, ignore_errors=True)
    return _success(workspace, source.metadata, mode, "initialized")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--mode", choices=("full", "backend-only"), default="full")
    args = parser.parse_args(argv)
    workspace: Path | None = None
    try:
        workspace = _resolve_workspace(args.workspace)
        return _json_result(initialize(workspace, args.mode))
    except InitError as exc:
        return _fail(exc, workspace)
    except Exception as exc:
        return _fail(InitError("TEMPLATE_INIT_FAILED", str(exc)), workspace)


if __name__ == "__main__":
    raise SystemExit(main())
