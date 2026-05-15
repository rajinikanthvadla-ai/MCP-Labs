import json
import os
from datetime import datetime
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("notes-server")

NOTES_DIR = os.path.expanduser("~/Documents/ai-notes")
os.makedirs(NOTES_DIR, exist_ok=True)


def _notes_file():
    return os.path.join(NOTES_DIR, "notes.json")


def _load_notes():
    if os.path.exists(_notes_file()):
        with open(_notes_file(), "r") as f:
            return json.load(f)
    return []


def _save_notes(notes):
    with open(_notes_file(), "w") as f:
        json.dump(notes, f, indent=2)


@mcp.tool()
def create_note(title: str, content: str, tags: str = "") -> str:
    """Create a new note.

    Args:
        title: Note title
        content: Note content (supports markdown)
        tags: Comma-separated tags (e.g., 'work,important,project-x')
    """
    notes = _load_notes()
    note = {
        "id": len(notes) + 1,
        "title": title,
        "content": content,
        "tags": [t.strip() for t in tags.split(",") if t.strip()],
        "created": datetime.now().isoformat(),
        "updated": datetime.now().isoformat()
    }
    notes.append(note)
    _save_notes(notes)
    return json.dumps({"success": True, "note_id": note["id"], "title": title})


@mcp.tool()
def list_notes(tag: str = "") -> str:
    """List all notes, optionally filtered by tag.

    Args:
        tag: Optional tag to filter by
    """
    notes = _load_notes()
    if tag:
        notes = [n for n in notes if tag in n.get("tags", [])]
    summary = [{
        "id": n["id"],
        "title": n["title"],
        "tags": n["tags"],
        "created": n["created"]
    } for n in notes]
    return json.dumps(summary, indent=2)


@mcp.tool()
def get_note(note_id: int) -> str:
    """Get a specific note by ID.

    Args:
        note_id: The note's ID number
    """
    notes = _load_notes()
    for note in notes:
        if note["id"] == note_id:
            return json.dumps(note, indent=2)
    return json.dumps({"error": f"Note {note_id} not found"})


@mcp.tool()
def search_notes(query: str) -> str:
    """Search notes by title or content.

    Args:
        query: Search text
    """
    notes = _load_notes()
    results = []
    for note in notes:
        if (query.lower() in note["title"].lower() or
                query.lower() in note["content"].lower()):
            results.append({
                "id": note["id"],
                "title": note["title"],
                "preview": note["content"][:100]
            })
    return json.dumps(results, indent=2)


if __name__ == "__main__":
    mcp.run(transport="stdio")
