
import os
import random
import requests
import json
from pathlib import Path

from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

# SETTINGS
PEXELS_API_KEY = os.environ["PEXELS_API_KEY"]
TOKEN_FILE = "token.json"
VIDEO_FILE = "robot_fight.mp4"
HISTORY_FILE = "uploaded_ids.json"

SCOPES = ["https://www.googleapis.com/auth/youtube.upload",
          "https://www.googleapis.com/auth/youtube.readonly"]


def get_youtube():
    creds = Credentials.from_authorized_user_file(
        TOKEN_FILE, SCOPES
    )

    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        with open(TOKEN_FILE, "w") as f:
            f.write(creds.to_json())

    return build("youtube", "v3", credentials=creds)


def load_history():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE) as f:
            return json.load(f)
    return []


def find_robot_video():
    queries = [
        "robot fight",
        "robot battle",
        "robot boxing",
        "fighting robots"
    ]

    headers = {"Authorization": PEXELS_API_KEY}

    for query in random.sample(queries, len(queries)):
        response = requests.get(
            "https://api.pexels.com/videos/search",
            headers=headers,
            params={"query": query, "per_page": 30},
            timeout=30
        )
        response.raise_for_status()

        videos = response.json().get("videos", [])

        history = load_history()
        videos = [v for v in videos if str(v["id"]) not in history]

        if videos:
            return random.choice(videos)

    return None


def download_video(video):
    files = video.get("video_files", [])

    files = [
        f for f in files
        if f.get("file_type") == "video/mp4"
        and f.get("width", 0) >= 480
    ]

    if not files:
        raise Exception("No suitable MP4 video found")

    best = max(files, key=lambda f: f.get("width", 0))

    response = requests.get(best["link"], timeout=120)
    response.raise_for_status()

    with open(VIDEO_FILE, "wb") as f:
        f.write(response.content)

    return str(video["id"])


def upload_video(youtube, video_id):
    title = "Amazing Robot Fight 🤖 | Robot Battle"

    description = f"""
Amazing robot battle video!

Robot Fight 🤖
Subscribe for more robot videos!

Source: Pexels
Pexels video ID: {video_id}

#RobotFight #RobotBattle #Robots
"""

    body = {
        "snippet": {
            "title": title,
            "description": description,
            "categoryId": "28",
            "tags": ["robot", "robot fight", "robot battle"]
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": False
        }
    }

    media = MediaFileUpload(
        VIDEO_FILE,
        mimetype="video/mp4",
        resumable=True
    )

    request = youtube.videos().insert(
        part="snippet,status",
        body=body,
        media_body=media
    )

    result = request.execute()

    history = load_history()
    history.append(str(video_id))

    with open(HISTORY_FILE, "w") as f:
        json.dump(history, f)

    print("UPLOAD SUCCESS!")
    print("YouTube URL: https://youtube.com/watch?v=" + result["id"])


def main():
    print("Searching Robot Fight videos...")

    video = find_robot_video()

    if not video:
        print("No new robot videos found.")
        return

    video_id = download_video(video)

    youtube = get_youtube()
    upload_video(youtube, video_id)

    if os.path.exists(VIDEO_FILE):
        os.remove(VIDEO_FILE)


if __name__ == "__main__":
    main()




