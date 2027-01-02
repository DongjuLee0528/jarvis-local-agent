---
name: ffmpeg-essentials
description: Inspect a workspace video and, when explicitly requested, create a trimmed, compressed, or vertical MP4 or extract one JPEG frame with bounded FFmpeg tools.
---

# FFmpeg Essentials for JARVIS

Use this route for an existing video file in the approved workspace. Call `probe_media` before making claims about its duration, dimensions, streams, or codecs. Metadata inspection is not visual or audible review; report that limit.

Only for an explicit transformation request, call `transform_media` with a new output filename in the workspace root. Supported operations are `trim` with start and duration in seconds, `compress` with fixed H.264/AAC output, `frame` with a selected time in seconds, and `vertical` with a fixed 720x1280 center crop. The host shows the source and operation, asks for approval, keeps the original untouched, and probes the new file before reporting success. Never request arbitrary FFmpeg arguments or claim that a failed or declined output exists.

For trim and frame extraction, use times supported by the inspected duration. Report the actual output path and measured metadata. Probe results cannot establish that cuts look right, audio is well mixed, captions are correct, or the media has cleared usage rights. Those checks need separate visual, audible, and licensing review.
