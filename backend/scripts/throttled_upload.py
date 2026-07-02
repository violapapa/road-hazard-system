"""Stream an MP4 multipart upload at a fixed rate without loading it into memory."""

import argparse
import http.client
import json
import time
from pathlib import Path
from urllib.parse import urlparse
from uuid import uuid4


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("video", type=Path)
    parser.add_argument("--url", default="http://127.0.0.1:8000/api/v1/videos/upload")
    parser.add_argument("--token", required=True)
    parser.add_argument("--bytes-per-second", type=int, default=1024 * 1024)
    args = parser.parse_args()
    boundary = f"road-hazard-{uuid4().hex}"
    prefix = (
        f'--{boundary}\r\nContent-Disposition: form-data; name="video"; filename="{args.video.name}"\r\nContent-Type: video/mp4\r\n\r\n'
    ).encode()
    suffix = f"\r\n--{boundary}--\r\n".encode()
    parsed = urlparse(args.url)
    connection_type = (
        http.client.HTTPSConnection
        if parsed.scheme == "https"
        else http.client.HTTPConnection
    )
    connection = connection_type(parsed.hostname, parsed.port, timeout=3600)
    content_length = len(prefix) + args.video.stat().st_size + len(suffix)
    connection.putrequest("POST", parsed.path)
    connection.putheader("Authorization", f"Bearer {args.token}")
    connection.putheader("Content-Type", f"multipart/form-data; boundary={boundary}")
    connection.putheader("Content-Length", str(content_length))
    connection.endheaders()
    connection.send(prefix)
    chunk_size = min(256 * 1024, args.bytes_per_second)
    started = time.perf_counter()
    sent = 0
    with args.video.open("rb") as source:
        while chunk := source.read(chunk_size):
            connection.send(chunk)
            sent += len(chunk)
            target_elapsed = sent / args.bytes_per_second
            delay = target_elapsed - (time.perf_counter() - started)
            if delay > 0:
                time.sleep(delay)
    connection.send(suffix)
    response = connection.getresponse()
    body = response.read()
    elapsed = time.perf_counter() - started
    print(
        json.dumps(
            {
                "status": response.status,
                "video_bytes": sent,
                "elapsed_seconds": round(elapsed, 3),
                "effective_mib_per_second": round(sent / 1024 / 1024 / elapsed, 3),
                "response": body.decode(errors="replace")[:1000],
            },
            indent=2,
        )
    )
    if response.status != 202:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
