"""Channel numbers, encrypted to STATS_CERT: the log is public, so nothing may be printed as it is."""
import base64, json, os, subprocess, tempfile
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

yt = build("youtube", "v3", cache_discovery=False, credentials=Credentials(
    None, refresh_token=os.environ["YT_REFRESH_TOKEN"], client_id=os.environ["YT_CLIENT_ID"],
    client_secret=os.environ["YT_CLIENT_SECRET"], token_uri="https://oauth2.googleapis.com/token"))
ch = yt.channels().list(part="statistics,contentDetails", mine=True).execute()["items"][0]
ids, page = [], None
while len(ids) < 100:
    got = yt.playlistItems().list(part="contentDetails", maxResults=50, pageToken=page,
                                  playlistId=ch["contentDetails"]["relatedPlaylists"]["uploads"]).execute()
    ids += [i["contentDetails"]["videoId"] for i in got["items"]]
    page = got.get("nextPageToken")
    if not page:
        break
videos = []
for i in range(0, len(ids), 50):
    for v in yt.videos().list(part="snippet,statistics,status", id=",".join(ids[i:i + 50])).execute()["items"]:
        videos.append({"title": v["snippet"]["title"], "at": v["snippet"]["publishedAt"],
                       "privacy": v["status"]["privacyStatus"], **v["statistics"]})
data = json.dumps({"channel": ch["statistics"], "videos": videos}).encode()
with tempfile.NamedTemporaryFile() as cert:
    cert.write(base64.b64decode(os.environ["STATS_CERT"])); cert.flush()
    out = subprocess.run(["openssl", "cms", "-encrypt", "-binary", "-aes-256-cbc", "-outform", "DER", cert.name],
                         input=data, capture_output=True, check=True).stdout
text = base64.b64encode(out).decode()
for i in range(0, len(text), 4000):
    print("SEALED " + text[i:i + 4000])
