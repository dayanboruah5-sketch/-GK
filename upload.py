import os
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

creds = Credentials(
    None,
    refresh_token=os.environ["YT_REFRESH_TOKEN"],
    client_id=os.environ["YT_CLIENT_ID"],
    client_secret=os.environ["YT_CLIENT_SECRET"],
    token_uri="https://oauth2.googleapis.com/token",
)
yt = build("youtube", "v3", credentials=creds)
title = open("title.txt", encoding="utf-8").read().strip()
body = {
    "snippet": {
        "title": title[:100],
        "description": "অসম GK কুইজ | Assam GK Quiz\nতুমি কিমানটা শুদ্ধ উত্তৰ দিব পাৰিলা? Comment কৰি জনোৱা!\n#Assam #AssamGK #AssameseQuiz #Shorts",
        "tags": ["Assam GK", "Assamese quiz", "Assam quiz", "GK"],
        "categoryId": "27",
    },
    "status": {
        "privacyStatus": os.environ.get("YT_PRIVACY", "private"),
        "selfDeclaredMadeForKids": False,
    },
}
req = yt.videos().insert(part="snippet,status", body=body,
                         media_body=MediaFileUpload("out.mp4", resumable=True))
res = None
while res is None:
    _, res = req.next_chunk()
print("Uploaded:", res["id"])
