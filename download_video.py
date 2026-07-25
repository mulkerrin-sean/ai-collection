#!/usr/bin/env python3
"""
Download HLS video from Champion Data Systems (champds.com) event pages.

Usage:
    python3 download_video.py [--url EVENT_URL] [--output FILENAME]

Examples:
    # Download using the direct HLS stream URL
    python3 download_video.py

    # Specify output filename
    python3 download_video.py --output meeting_video.mp4
"""

import argparse
import os
import re
import subprocess
import sys
import urllib.request
import urllib.error


def download_with_ffmpeg(m3u8_url: str, output_file: str) -> bool:
    """Download HLS stream using ffmpeg."""
    try:
        subprocess.run(["ffmpeg", "-version"], capture_output=True, check=True)
    except (FileNotFoundError, subprocess.CalledProcessError):
        return False

    cmd = [
        "ffmpeg",
        "-i", m3u8_url,
        "-c", "copy",       # copy streams without re-encoding
        "-bsf:a", "aac_adtstoasc",  # fix audio stream if needed
        "-movflags", "+faststart",
        "-y",                # overwrite output
        output_file,
    ]
    print(f"Downloading with ffmpeg to: {output_file}")
    result = subprocess.run(cmd)
    return result.returncode == 0


def download_with_python(m3u8_url: str, output_file: str) -> bool:
    """
    Download HLS stream using pure Python.
    Fetches the .m3u8 playlist, then downloads and concatenates all .ts segments.
    """
    print(f"Fetching playlist: {m3u8_url}")
    try:
        req = urllib.request.Request(m3u8_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            playlist_text = resp.read().decode("utf-8")
    except urllib.error.URLError as e:
        print(f"Error fetching playlist: {e}")
        return False

    # Check if this is a master playlist (contains other .m3u8 references)
    variant_urls = []
    for line in playlist_text.splitlines():
        line = line.strip()
        if line and not line.startswith("#") and line.endswith(".m3u8"):
            variant_urls.append(line)

    base_url = m3u8_url.rsplit("/", 1)[0] + "/"

    if variant_urls:
        # Pick the last variant (usually highest quality)
        variant = variant_urls[-1]
        if not variant.startswith("http"):
            variant = base_url + variant
        print(f"Found variant playlist, using: {variant}")
        req = urllib.request.Request(variant, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            playlist_text = resp.read().decode("utf-8")
        base_url = variant.rsplit("/", 1)[0] + "/"

    # Extract .ts segment URLs
    segments = []
    for line in playlist_text.splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            if not line.startswith("http"):
                line = base_url + line
            segments.append(line)

    if not segments:
        print("No video segments found in playlist.")
        print("Playlist content:")
        print(playlist_text[:2000])
        return False

    print(f"Found {len(segments)} segments to download.")

    with open(output_file, "wb") as out:
        for i, seg_url in enumerate(segments, 1):
            print(f"\rDownloading segment {i}/{len(segments)}...", end="", flush=True)
            try:
                req = urllib.request.Request(seg_url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=60) as resp:
                    while True:
                        chunk = resp.read(65536)
                        if not chunk:
                            break
                        out.write(chunk)
            except urllib.error.URLError as e:
                print(f"\nError downloading segment {i}: {e}")
                return False

    print(f"\nDone! Saved to: {output_file}")
    # Note: the output will be a .ts container. If ffmpeg is available, remux to mp4.
    ts_file = output_file
    try:
        subprocess.run(["ffmpeg", "-version"], capture_output=True, check=True)
        mp4_file = output_file
        tmp_ts = output_file + ".ts"
        os.rename(ts_file, tmp_ts)
        cmd = ["ffmpeg", "-i", tmp_ts, "-c", "copy", "-y", mp4_file]
        result = subprocess.run(cmd, capture_output=True)
        if result.returncode == 0:
            os.remove(tmp_ts)
            print(f"Remuxed to MP4: {mp4_file}")
        else:
            os.rename(tmp_ts, ts_file)
    except (FileNotFoundError, subprocess.CalledProcessError):
        print(f"Note: Install ffmpeg to remux the .ts file into a proper .mp4 container.")

    return True


def main():
    default_url = (
        "https://securestream11.champds.com/VOD/GuilderlandNY/"
        "2026-01/f2e7345220bfb13053e7802a5363c39a654e915c.mp4/"
        "index.m3u8?PLAY&isVOD=true"
    )

    parser = argparse.ArgumentParser(description="Download HLS video from champds.com")
    parser.add_argument("--url", default=default_url, help="HLS .m3u8 URL")
    parser.add_argument("--output", "-o", default="guilderland_zba_2026-01-07.mp4",
                        help="Output filename")
    args = parser.parse_args()

    print(f"Stream URL: {args.url}")
    print(f"Output: {args.output}")
    print()

    # Try ffmpeg first (best quality, proper container)
    if download_with_ffmpeg(args.url, args.output):
        print(f"Successfully downloaded: {args.output}")
        return

    print("ffmpeg not available, falling back to pure Python downloader...")
    if download_with_python(args.url, args.output):
        print(f"Successfully downloaded: {args.output}")
    else:
        print("\nDownload failed. To install ffmpeg:")
        print("  Ubuntu/Debian: sudo apt install ffmpeg")
        print("  macOS:         brew install ffmpeg")
        print("  Windows:       choco install ffmpeg")


if __name__ == "__main__":
    main()
