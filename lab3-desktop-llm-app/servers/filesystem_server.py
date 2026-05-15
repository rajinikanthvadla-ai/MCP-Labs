import os
import json
from pathlib import Path
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("filesystem-server")

ALLOWED_DIR = os.path.expanduser("~/Documents")


def _safe_path(path: str) -> str:
    """Ensure path is within allowed directory"""
    full_path = os.path.abspath(os.path.join(ALLOWED_DIR, path))
    if not full_path.startswith(os.path.abspath(ALLOWED_DIR)):
        raise ValueError("Access denied: path outside allowed directory")
    return full_path


@mcp.tool()
def read_file(path: str) -> str:
    """Read a file from the Documents folder.

    Args:
        path: Relative path from Documents folder (e.g., 'notes/todo.txt')
    """
    try:
        full_path = _safe_path(path)
        with open(full_path, "r", encoding="utf-8") as f:
            content = f.read()
        return json.dumps({"path": path, "content": content, "size": len(content)})
    except FileNotFoundError:
        return json.dumps({"error": f"File not found: {path}"})
    except ValueError as e:
        return json.dumps({"error": str(e)})


@mcp.tool()
def list_directory(path: str = "") -> str:
    """List files and folders in a directory within Documents.

    Args:
        path: Relative path from Documents folder (empty = root)
    """
    try:
        full_path = _safe_path(path)
        entries = []
        for entry in sorted(Path(full_path).iterdir()):
            entries.append({
                "name": entry.name,
                "type": "directory" if entry.is_dir() else "file",
                "size": entry.stat().st_size if entry.is_file() else None
            })
        return json.dumps(entries, indent=2)
    except FileNotFoundError:
        return json.dumps({"error": f"Directory not found: {path}"})


@mcp.tool()
def write_file(path: str, content: str) -> str:
    """Write content to a file in the Documents folder.

    Args:
        path: Relative path from Documents folder
        content: Text content to write
    """
    try:
        full_path = _safe_path(path)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        with open(full_path, "w", encoding="utf-8") as f:
            f.write(content)
        return json.dumps({"success": True, "path": path, "bytes_written": len(content)})
    except ValueError as e:
        return json.dumps({"error": str(e)})


@mcp.tool()
def search_files(query: str, extension: str = "") -> str:
    """Search for files containing a query string in their name.

    Args:
        query: Text to search for in file names
        extension: Optional file extension filter (e.g., '.py', '.md')
    """
    results = []
    for root, dirs, files in os.walk(ALLOWED_DIR):
        for file in files:
            if extension and not file.endswith(extension):
                continue
            if query.lower() in file.lower():
                rel_path = os.path.relpath(os.path.join(root, file), ALLOWED_DIR)
                results.append({"name": file, "path": rel_path})
    return json.dumps(results[:20], indent=2)


if __name__ == "__main__":
    mcp.run(transport="stdio")
