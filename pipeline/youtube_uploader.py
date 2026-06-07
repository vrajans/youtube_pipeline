"""
youtube_uploader.py — Upload videos to YouTube via the YouTube Data API v3.

Features:
  - OAuth2 authentication (token saved locally — one-time browser login)
  - Upload a video file with full metadata
  - Auto-schedule publish time (IST-aware for Varath's audience)
  - Set thumbnail after upload
  - Return video URL and ID

Setup (one-time):
  1. Go to https://console.cloud.google.com/
  2. Create a project → Enable "YouTube Data API v3"
  3. Create OAuth 2.0 credentials (Desktop App type)
  4. Download client_secret.json → place in the project root
  5. Set YOUTUBE_CLIENT_SECRET_FILE=client_secret.json in .env
  6. First run opens browser for Google login — token saved as youtube_token.json
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from rich.console import Console

from .config import cfg

console = Console()

# IST = UTC+5:30
IST = timezone(timedelta(hours=5, minutes=30))

# YouTube category IDs
CATEGORY_EDUCATION = "27"
CATEGORY_SCIENCE   = "28"

# Optimal publish times for Varath's audience (Tue/Thu 7 PM IST)
OPTIMAL_DAYS = {1: "Tuesday", 3: "Thursday"}   # weekday index (Mon=0)
OPTIMAL_HOUR_IST = 19  # 7 PM IST


@dataclass
class UploadResult:
    topic: str
    success: bool = False
    video_id: str = ""
    video_url: str = ""
    scheduled_time: Optional[datetime] = None
    error: str = ""

    @property
    def youtube_url(self) -> str:
        return f"https://www.youtube.com/watch?v={self.video_id}" if self.video_id else ""


def _get_youtube_client():
    """Build and return an authenticated YouTube API client."""
    try:
        from googleapiclient.discovery import build
        from google_auth_oauthlib.flow import InstalledAppFlow
        from google.oauth2.credentials import Credentials
        from google.auth.transport.requests import Request
    except ImportError:
        raise ImportError(
            "YouTube uploader requires extra packages.\n"
            "Run: pip install google-api-python-client google-auth-oauthlib google-auth-httplib2"
        )

    SCOPES = ["https://www.googleapis.com/auth/youtube.upload",
              "https://www.googleapis.com/auth/youtube"]

    secret_file = Path(os.getenv("YOUTUBE_CLIENT_SECRET_FILE", "client_secret.json"))
    token_file  = Path(os.getenv("YOUTUBE_TOKEN_FILE", "youtube_token.json"))

    if not secret_file.exists():
        raise FileNotFoundError(
            f"YouTube OAuth credentials not found at '{secret_file}'.\n"
            "Download client_secret.json from Google Cloud Console and place it in the project root.\n"
            "See pipeline/youtube_uploader.py docstring for full setup instructions."
        )

    creds = None
    if token_file.exists():
        creds = Credentials.from_authorized_user_file(str(token_file), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(str(secret_file), SCOPES)
            creds = flow.run_local_server(port=0)
        token_file.write_text(creds.to_json())
        console.print(f"  [green]✓ YouTube token saved → {token_file}[/green]")

    return build("youtube", "v3", credentials=creds)


def _next_optimal_publish_time() -> datetime:
    """
    Return the next Tuesday or Thursday at 7 PM IST as a UTC datetime.
    If today is already Tue/Thu and it's before 7 PM IST, use today.
    """
    now_ist = datetime.now(IST)
    for days_ahead in range(8):
        candidate = now_ist + timedelta(days=days_ahead)
        if candidate.weekday() in OPTIMAL_DAYS:
            publish_ist = candidate.replace(
                hour=OPTIMAL_HOUR_IST, minute=0, second=0, microsecond=0
            )
            if publish_ist > now_ist + timedelta(minutes=15):
                return publish_ist.astimezone(timezone.utc)
    # Fallback: 3 days from now at 7 PM IST
    fallback = now_ist + timedelta(days=3)
    return fallback.replace(hour=OPTIMAL_HOUR_IST, minute=0, second=0).astimezone(timezone.utc)


def upload_video(
    video_path: Path,
    title: str,
    description: str,
    tags: list[str],
    thumbnail_path: Optional[Path] = None,
    schedule_time: Optional[datetime] = None,
    category_id: str = CATEGORY_EDUCATION,
    made_for_kids: bool = False,
    dry_run: bool = False,
) -> UploadResult:
    """
    Upload a video to YouTube with full metadata.

    Args:
        video_path:     Path to the .mp4 video file
        title:          Video title (max 100 chars)
        description:    Full video description
        tags:           List of tag strings
        thumbnail_path: Optional path to thumbnail PNG/JPG
        schedule_time:  When to publish (UTC). If None, uses next optimal slot.
        category_id:    YouTube category ID (default: Education = 27)
        made_for_kids:  Set True for children's content
        dry_run:        If True, validate everything but don't actually upload

    Returns:
        UploadResult with video_id and scheduled_time
    """
    result = UploadResult(topic=title)

    if not video_path.exists():
        result.error = f"Video file not found: {video_path}"
        console.print(f"  [red]✗ {result.error}[/red]")
        return result

    scheduled = schedule_time or _next_optimal_publish_time()
    result.scheduled_time = scheduled
    schedule_str = scheduled.strftime("%Y-%m-%dT%H:%M:%S.000Z")

    console.print(f"\n[bold cyan]📤 Uploading to YouTube:[/bold cyan] {title[:60]}")
    console.print(f"  [dim]→ Scheduled: {scheduled.astimezone(IST).strftime('%a %d %b %Y %I:%M %p IST')}[/dim]")

    if dry_run:
        console.print("  [yellow]DRY RUN — skipping actual upload[/yellow]")
        result.success = True
        result.video_id = "DRY_RUN_ID"
        result.video_url = "https://www.youtube.com/watch?v=DRY_RUN_ID"
        return result

    try:
        from googleapiclient.http import MediaFileUpload

        youtube = _get_youtube_client()

        body = {
            "snippet": {
                "title": title[:100],
                "description": description[:5000],
                "tags": tags[:500],
                "categoryId": category_id,
                "defaultLanguage": "en",
            },
            "status": {
                "privacyStatus": "private",          # always private initially
                "publishAt": schedule_str,            # schedules auto-publish
                "selfDeclaredMadeForKids": made_for_kids,
                "madeForKids": made_for_kids,
            },
        }

        console.print(f"  [dim]→ Uploading {video_path.stat().st_size / 1e6:.1f} MB...[/dim]")

        media = MediaFileUpload(
            str(video_path),
            mimetype="video/mp4",
            resumable=True,
            chunksize=10 * 1024 * 1024,  # 10 MB chunks
        )

        request = youtube.videos().insert(
            part=",".join(body.keys()),
            body=body,
            media_body=media,
        )

        response = None
        while response is None:
            status, response = request.next_chunk()
            if status:
                pct = int(status.progress() * 100)
                console.print(f"  [dim]  Upload progress: {pct}%[/dim]", end="\r")

        result.video_id  = response["id"]
        result.video_url = f"https://www.youtube.com/watch?v={result.video_id}"
        result.success   = True

        console.print(f"  [green]✓ Uploaded[/green] → {result.video_url}")

        # Set thumbnail if provided
        if thumbnail_path and thumbnail_path.exists():
            console.print("  [dim]→ Setting thumbnail...[/dim]")
            youtube.thumbnails().set(
                videoId=result.video_id,
                media_body=MediaFileUpload(str(thumbnail_path)),
            ).execute()
            console.print("  [green]✓ Thumbnail set[/green]")

        console.print(
            f"  [bold green]✓ Video scheduled for "
            f"{scheduled.astimezone(IST).strftime('%a %d %b at %I:%M %p IST')}[/bold green]"
        )

    except Exception as e:
        result.error = str(e)
        result.success = False
        console.print(f"  [red]✗ Upload failed: {e}[/red]")

    return result


def upload_short(
    video_path: Path,
    title: str,
    description: str,
    tags: list[str],
    dry_run: bool = False,
) -> UploadResult:
    """
    Upload a YouTube Short (< 60 sec vertical video).
    Shorts are always published immediately (no scheduling).
    Adds #Shorts to title and tags automatically.
    """
    short_title = f"{title[:90]} #Shorts"
    short_tags  = tags + ["Shorts", "YouTubeShorts"]
    short_desc  = f"{description}\n\n#Shorts #DataAndAI #MicroSkilling"

    console.print(f"\n[bold cyan]📱 Uploading Short:[/bold cyan] {title[:50]}")

    result = UploadResult(topic=title)

    if dry_run:
        console.print("  [yellow]DRY RUN — skipping upload[/yellow]")
        result.success = True
        result.video_id = "DRY_SHORT_ID"
        return result

    try:
        from googleapiclient.http import MediaFileUpload

        youtube = _get_youtube_client()

        body = {
            "snippet": {
                "title": short_title[:100],
                "description": short_desc[:5000],
                "tags": short_tags[:500],
                "categoryId": CATEGORY_EDUCATION,
            },
            "status": {
                "privacyStatus": "public",   # Shorts go public immediately
                "selfDeclaredMadeForKids": False,
            },
        }

        media = MediaFileUpload(str(video_path), mimetype="video/mp4", resumable=True)
        request = youtube.videos().insert(
            part=",".join(body.keys()), body=body, media_body=media
        )
        _, response = request.next_chunk()
        while response is None:
            _, response = request.next_chunk()

        result.video_id  = response["id"]
        result.video_url = f"https://www.youtube.com/watch?v={result.video_id}"
        result.success   = True
        console.print(f"  [green]✓ Short uploaded[/green] → {result.video_url}")

    except Exception as e:
        result.error = str(e)
        console.print(f"  [red]✗ Short upload failed: {e}[/red]")

    return result
