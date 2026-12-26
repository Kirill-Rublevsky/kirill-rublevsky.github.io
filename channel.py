"""Read the latest public message without a bot or Telegram credentials."""
from html.parser import HTMLParser
from pathlib import Path
import json, re, subprocess

class Channel(HTMLParser):
    def __init__(self):
        super().__init__()
        self.posts = []
        self.depth = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        mid = re.fullmatch(r"minizevs/(\d+)", a.get("data-post",""), re.I)
        if mid:
            self.posts.append(dict(id=int(mid[1]),text="",date=""))
            self.depth = 0
        if not self.posts:
            return
        for marker, kind in [("message_video_wrap","video"),("message_photo_wrap","photo"),("message_voice","voice"),("message_roundvideo","round")]:
            if marker in a.get("class",""):
                self.posts[-1].setdefault("media",kind)
        if tag == "time" and a.get("datetime"):
            self.posts[-1]["date"] = a["datetime"]
        if tag == "div" and (self.depth or "tgme_widget_message_text" in a.get("class","").split()):
            self.depth += 1
        if self.depth and tag == "br":
            self.handle_data(" ")

    def handle_endtag(self, tag):
        if tag=="div" and self.depth:
            self.depth -= 1

    def handle_data(self, s):
        if self.depth:
            self.posts[-1]["text"] += s

if __name__ == "__main__":
    page = subprocess.check_output(["curl","-fsSL","--retry","1","--max-time","15",
        "https://t.me/s/minizevs"]).decode()
    parser = Channel()
    parser.feed(page)
    post = max(parser.posts,key=lambda x:x["id"],default=None)
    if post:
        caption = " ".join(post["text"].split())
        post["text"] = caption[:180] + ("…" if len(caption)>180 else "")
        print("Public post available",post["id"])
    else:
        print("::warning::Public Telegram feed not available")
    Path("channel.json").write_text(json.dumps(post or {}),encoding="utf8")
