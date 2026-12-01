#!/usr/bin/env python3
"""Upload local images/video/audio to GMI and print a public URL per file.

usage: upload.py FILE [FILE...]

The signed file_type and the PUT Content-Type must match exactly or the storage
backend answers 403 SignatureDoesNotMatch. WebP and other stray image formats
are converted to JPEG with ffmpeg first; PNG is uploaded as-is.

Requires GMI_API_KEY in the environment.
"""
import json
import os
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request

BASE = "https://console.gmicloud.ai/api/v1/ie/requestqueue/apikey"
CTYPE = {
    "jpeg": "image/jpeg",
    "jpg": "image/jpg",
    "png": "image/png",
    "mp4": "video/mp4",
    "mp3": "audio/mpeg",
    "wav": "audio/wav",
}


def key():
    k = os.environ.get("GMI_API_KEY")
    if not k:
        sys.exit("GMI_API_KEY is not set (export it, or `set -a; . ./.env; set +a`)")
    return k


def to_jpeg(path):
    fd, tmp = tempfile.mkstemp(suffix=".jpg")
    os.close(fd)
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", path,
         "-frames:v", "1", "-pix_fmt", "yuvj420p", "-q:v", "2", tmp],
        check=True,
    )
    return tmp


def upload(path):
    ext = os.path.splitext(path)[1].lower().lstrip(".")
    if ext == "jpg":
        ext = "jpeg"
    if ext not in CTYPE:
        path, ext = to_jpeg(path), "jpeg"
    if ext not in CTYPE:
        sys.exit(f"unsupported file type: {path}")

    req = urllib.request.Request(
        BASE + "/upload-url",
        method="POST",
        data=json.dumps({"file_name": os.path.splitext(os.path.basename(path))[0] + "." + ext,
                         "file_type": ext}).encode(),
        headers={"Authorization": f"Bearer {key()}", "Content-Type": "application/json"},
    )
    try:
        r = json.load(urllib.request.urlopen(req, timeout=60))
    except urllib.error.HTTPError as e:
        sys.exit(f"[upload] signed url failed {e.code}: {e.read()[:500].decode(errors='replace')}")

    put = urllib.request.Request(
        r["upload_url"], method="PUT",
        data=open(path, "rb").read(), headers={"Content-Type": CTYPE[ext]},
    )
    try:
        urllib.request.urlopen(put, timeout=300).read()
    except urllib.error.HTTPError as e:
        sys.exit(f"[upload] PUT failed {e.code}: {e.read()[:500].decode(errors='replace')}")
    return r["public_url"]


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for f in sys.argv[1:]:
        print(upload(f), flush=True)


if __name__ == "__main__":
    main()
