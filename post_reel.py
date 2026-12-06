import json
import os
import random
import sys
import time
import urllib.parse
import urllib.request

IG_USER_ID = os.environ["IG_USER_ID"]
IG_ACCESS_TOKEN = os.environ["IG_ACCESS_TOKEN"]
SKIP_JITTER = os.environ.get("SKIP_JITTER", "false").lower() == "true"

GITHUB_REPO = "yomanwatsgia/ig-autoposter-musicxmediaa"
RAW_BASE_URL = f"https://raw.githubusercontent.com/{GITHUB_REPO}/main/output_videos"
VIDEOS_DIR = "output_videos"
POSTED_FILE = "posted.json"

HASHTAG_POOL = [
    "#music", "#musicvibes", "#newmusic", "#musician", "#song", "#beats",
    "#chillvibes", "#latenightvibes", "#musiclover", "#soundtrack", "#instamusic",
    "#reelsmusic", "#musicislife", "#vibes", "#feelthemusic", "#goodmusic",
    "#indieartist", "#musicproducer", "#audio", "#melody", "#rhythm",
    "#headphoneson", "#moodmusic", "#trendingaudio", "#originalsound",
    "#musicreel", "#aestheticvibes", "#nightdrive", "#playlist", "#soundon"
]

CAPTIONS = [
    "Turn the volume up and let this one sink in.",
    "Late night thoughts hit different with the right track.",
    "Put your headphones on — this vibe speaks for itself.",
    "No skips on this one. Just pure sound.",
    "When the beat drops at the exact right moment.",
    "Made for quiet nights and loud speakers.",
    "Some melodies stay in your head all week.",
    "Close your eyes and just listen.",
    "This sound hits a different frequency.",
    "On repeat until further notice.",
    "Good music doesn't need an explanation.",
    "Press play and forget the noise outside.",
    "Built for the late-night drive playlist.",
    "Feel every second of this rhythm.",
    "That one track you didn't know you needed today.",
    "Simple visuals, heavy vibes.",
    "Let the bassline do the talking.",
    "A little piece of calm in the middle of the day.",
    "Sound on. World off.",
    "Every beat tells its own story.",
    "If you're scrolling at midnight, this one's for you.",
    "Clean cuts, cleaner sound.",
    "Nothing beats a fresh track on a quiet evening.",
    "Save this for your next late-night session.",
    "Just raw energy and good frequencies.",
    "When the mood matches the melody.",
    "Drop a like if this hit your vibe.",
    "Music is the only language everyone understands.",
    "Another piece of the soundscape.",
    "Keep this in rotation all week.",
    "Letting the tempo set the pace today.",
    "One more track for the real listeners.",
    "Headphones recommended for this one.",
    "Pure atmosphere from start to finish.",
    "Sometimes you just need 15 seconds of good music.",
    "Vibe check: passed.",
    "Crafted for the ones who actually listen.",
    "That feeling when a song clicks instantly.",
    "No filler, just the right sound.",
    "Turn it up a notch.",
    "A fresh cut for your feed.",
    "Stay for the beat.",
    "Music hits harder when the visuals move with it.",
    "Your daily dose of sound.",
    "Keep the volume where it belongs — all the way up.",
    "Lost in the rhythm.",
    "Another one for the playlist.",
    "Just good energy, nothing else.",
    "Listen closely.",
    "End-to-end vibes.",
]


def api_request(url, data=None):
    if data is not None:
        encoded = urllib.parse.urlencode(data).encode("utf-8")
        req = urllib.request.Request(url, data=encoded, method="POST")
    else:
        req = urllib.request.Request(url, method="GET")
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


from datetime import datetime, timezone, timedelta

def main():
    if not SKIP_JITTER:
        ist_now = datetime.now(timezone(timedelta(hours=5, minutes=30)))
        hour = ist_now.hour
        if 4 <= hour < 10:
            max_sec = 5 * 3600  # 5 AM - 10 AM IST
        elif 11 <= hour < 14:
            max_sec = 2 * 3600  # 12 PM - 2 PM IST
        else:
            max_sec = 3 * 3600  # 7 PM - 10 PM IST
        jitter_sec = random.randint(60, max_sec - 60)
        print(f"Sleeping {jitter_sec // 60}m {jitter_sec % 60}s for natural window timing...")
        time.sleep(jitter_sec)

    with open(POSTED_FILE, "r", encoding="utf-8") as f:
        posted = json.load(f)

    all_videos = sorted(
        v for v in os.listdir(VIDEOS_DIR) if v.lower().endswith(".mp4")
    )
    remaining = [v for v in all_videos if v not in posted]
    if not remaining:
        print("All videos have been posted!")
        return

    video_name = remaining[0]
    idx = all_videos.index(video_name)
    base_caption = CAPTIONS[idx % len(CAPTIONS)]
    tags = " ".join(random.sample(HASHTAG_POOL, random.randint(6, 9)))
    full_caption = f"{base_caption}\n\n{tags}"

    video_url = f"{RAW_BASE_URL}/{urllib.parse.quote(video_name)}"
    print(f"Posting {video_name} -> {video_url}")

    container = api_request(
        f"https://graph.instagram.com/v21.0/{IG_USER_ID}/media",
        {
            "media_type": "REELS",
            "video_url": video_url,
            "caption": full_caption,
            "audio_name": "Scene Mera High",
            "share_to_feed": "true",
            "access_token": IG_ACCESS_TOKEN,
        },
    )
    creation_id = container["id"]
    print(f"Container created: {creation_id}")

    for _ in range(30):
        time.sleep(10)
        status_resp = api_request(
            f"https://graph.instagram.com/v21.0/{creation_id}?fields=status_code&access_token={IG_ACCESS_TOKEN}"
        )
        status = status_resp.get("status_code")
        print(f"Container status: {status}")
        if status == "FINISHED":
            break
        if status == "ERROR":
            print("Container processing failed:", status_resp)
            sys.exit(1)
    else:
        print("Timed out waiting for container to finish.")
        sys.exit(1)

    published = api_request(
        f"https://graph.instagram.com/v21.0/{IG_USER_ID}/media_publish",
        {
            "creation_id": creation_id,
            "access_token": IG_ACCESS_TOKEN,
        },
    )
    print(f"Published! Media ID: {published.get('id')}")

    posted.append(video_name)
    with open(POSTED_FILE, "w", encoding="utf-8") as f:
        json.dump(posted, f, indent=2)


if __name__ == "__main__":
    main()
