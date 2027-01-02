---
name: agents-video-thumbnails
description: Extract one JPEG poster frame from an approved workspace video after user approval.
---

# Video Thumbnail Extraction for JARVIS

Use alongside FFmpeg Essentials for an explicit thumbnail or poster-frame request. Probe the existing workspace video, choose a time within its measured duration, and call `transform_media` with operation `frame` and a new `.jpg` filename in the workspace root. The host requires approval and verifies the new image file. A single extracted frame is not a designed cover, contact sheet, or visual quality assessment. Do not claim the frame is sharp, representative, or rights-cleared without a separate visual review.
