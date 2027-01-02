---
name: agents-video-vertical-shorts
description: Create one center-cropped 720x1280 MP4 from an approved workspace video after user approval.
---

# Vertical Video Crop for JARVIS

Use alongside FFmpeg Essentials for an explicit vertical video, Shorts, or Reels request. Probe the existing workspace video and call `transform_media` with operation `vertical` and a new `.mp4` filename in the workspace root. The host uses a fixed center crop, H.264/AAC encoding, approval, and output dimension verification. This route does not track a subject, choose a highlight, add captions, check platform-specific safe areas, or inspect how the result looks or sounds. State those limits when reporting the output.
