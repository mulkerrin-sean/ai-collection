#!/bin/bash
# Extract audio from Guilderland ZBA video stream
# Source: Guilderland NY VOD (January 2026)

ffmpeg -i "https://securestream11.champds.com/VOD/GuilderlandNY//2026-01/f2e7345220bfb13053e7802a5363c39a654e915c.mp4/index.m3u8?PLAY&isVOD=true" \
  -vn \
  -acodec libmp3lame \
  -ab 128k \
  guilderland_zba_audio.mp3
