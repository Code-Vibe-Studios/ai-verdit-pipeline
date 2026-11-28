"""YouTube Data API upload (resumable). NOTE: unverified API projects are forced to private by YouTube until audited."""
import os, time
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from googleapiclient.errors import HttpError

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]

def service():
    c = Credentials(None, refresh_token=os.environ["YT_REFRESH_TOKEN"], token_uri="https://oauth2.googleapis.com/token",
                    client_id=os.environ["YT_CLIENT_ID"], client_secret=os.environ["YT_CLIENT_SECRET"], scopes=SCOPES)
    c.refresh(Request()); return build("youtube", "v3", credentials=c, cache_discovery=False)

def upload(yt, path, title, description, tags, privacy="private", thumb=None):
    body = {"snippet": {"title": title[:100], "description": description[:4900], "tags": tags[:15], "categoryId": "28", "defaultLanguage": "en", "defaultAudioLanguage": "en"},
            "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True}}
    media = MediaFileUpload(path, mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True)
    req = yt.videos().insert(part="snippet,status", body=body, media_body=media); resp = None; tries = 0
    while resp is None:
        try: _, resp = req.next_chunk()
        except HttpError as e:
            if e.resp.status in (500, 502, 503, 504) and tries < 6: tries += 1; time.sleep(2 ** tries); continue
            raise
    vid = resp["id"]
    if thumb:
        try: yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(thumb, mimetype="image/png")).execute()
        except Exception as e: print("thumbnail failed (needs a phone-verified channel):", e)
    return vid
