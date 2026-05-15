import os
import json
import pickle
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

load_dotenv()

SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]
mcp = FastMCP("drive-mcp-server")


def get_drive_service():
    creds = None
    if os.path.exists("token.pickle"):
        with open("token.pickle", "rb") as token:
            creds = pickle.load(token)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                "credentials.json", SCOPES)
            creds = flow.run_local_server(port=0)
        with open("token.pickle", "wb") as token:
            pickle.dump(creds, token)

    return build("drive", "v3", credentials=creds)


@mcp.tool()
def search_files(query: str, max_results: int = 10) -> str:
    """Search for files in Google Drive.

    Args:
        query: Search query (e.g., 'design document', 'Q4 report')
        max_results: Max number of results (default: 10)
    """
    service = get_drive_service()
    results = service.files().list(
        q=f"fullText contains '{query}'",
        pageSize=max_results,
        fields="files(id, name, mimeType, modifiedTime, webViewLink)"
    ).execute()

    files = results.get("files", [])
    return json.dumps([{
        "name": f["name"],
        "type": f["mimeType"],
        "modified": f["modifiedTime"],
        "link": f.get("webViewLink", "")
    } for f in files], indent=2)


@mcp.tool()
def read_document(file_id: str) -> str:
    """Read the content of a Google Doc by its file ID.

    Args:
        file_id: The Google Drive file ID
    """
    service = get_drive_service()
    content = service.files().export(
        fileId=file_id, mimeType="text/plain"
    ).execute()

    return json.dumps({
        "content": content.decode("utf-8") if isinstance(content, bytes) else content
    }, indent=2)


@mcp.tool()
def list_recent_files(max_results: int = 10) -> str:
    """List recently modified files in Google Drive."""
    service = get_drive_service()
    results = service.files().list(
        orderBy="modifiedTime desc",
        pageSize=max_results,
        fields="files(id, name, mimeType, modifiedTime, webViewLink)"
    ).execute()

    files = results.get("files", [])
    return json.dumps([{
        "name": f["name"],
        "id": f["id"],
        "type": f["mimeType"],
        "modified": f["modifiedTime"],
        "link": f.get("webViewLink", "")
    } for f in files], indent=2)


@mcp.tool()
def list_folder_contents(folder_id: str = "root") -> str:
    """List contents of a Google Drive folder.

    Args:
        folder_id: Folder ID (use 'root' for top-level)
    """
    service = get_drive_service()
    results = service.files().list(
        q=f"'{folder_id}' in parents",
        pageSize=50,
        fields="files(id, name, mimeType, modifiedTime)"
    ).execute()

    files = results.get("files", [])
    return json.dumps([{
        "name": f["name"],
        "id": f["id"],
        "type": "folder" if "folder" in f["mimeType"] else "file",
        "modified": f["modifiedTime"]
    } for f in files], indent=2)


if __name__ == "__main__":
    mcp.run(transport="stdio")
