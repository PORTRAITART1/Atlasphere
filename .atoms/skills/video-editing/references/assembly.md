# Local trims and short overlap joins

Requires installed FFmpeg/ffprobe and Python standard library. Run `scripts/assemble.py` by its absolute path with stdin JSON. Files stay local; this path does not use a model or require upload.

```json
{
  "outputDir": "/workspace/video/exports/continuity-v1",
  "fps": 24,
  "resolution": 720,
  "aspect": "16:9",
  "transitionFrames": 2,
  "clips": [
    {"path": "/workspace/part-a.mp4", "inPoint": 0, "outPoint": 18},
    {"path": "/workspace/part-b.mp4", "inPoint": 0, "outPoint": 14},
    {"path": "/workspace/reaction.mp4", "inPoint": 0, "outPoint": 3, "transitionFrames": 0}
  ]
}
```

`outputDir` must be new; the script never overwrites sources or earlier exports. Each local `path` is resolved against the working directory; prefer absolute paths. `inPoint` defaults to 0, `outPoint` to probed source duration, `muted` to false. Supported fps: 24/25/30/60; resolution: 720/1080; aspect: 16:9/9:16/1:1.

`transitionFrames` applies to the **incoming** clip. The standalone default is 2, with per-clip overrides of 0/2/4/6; the first clip must be 0. Use 2 for strong continuity between separately generated clips, 4/6 only when explicitly choosing a longer overlap, and 0 for a deliberate cut. Check action phase, position and dialogue before choosing trim points. A deliberate large reframing normally stays a hard cut; short dissolves across displaced subjects can create double silhouettes. Treat its sound continuity separately rather than forcing the paired overlap. Do not overlap words or duplicate a timed footstep/impact; keep the complete utterance or place the seam in a pause.

The actual overlap is capped at half of either adjacent clip's frame count. Output length is the sum of trimmed frame counts minus actual overlaps. At 24 fps, 2 frames = 0.0833 s; at 30 fps it is 0.0667 s. Record this time reduction instead of stretching footage to match the old duration.

The shared core normalizes video size, frame rate/timebase and PTS, uses `xfade` for video and equal-power `acrossfade` for 48 kHz stereo audio, pads missing/short audio with silence, then encodes once. Output contains `film.mp4` and `receipt.json` with source hashes, resolved trims, requested/actual overlaps, frame layout and measured output duration. Padding a silent source does not restore its missing content.

For an existing project, set each incoming clip's `transitionFrames` explicitly and render through `video-project/scripts/render.py`. Omitted project fields retain legacy hard cuts (0), so choosing natural joins is the planner's responsibility. Composition timing, target duration and join evidence use the shortened layout. Install both sibling skills for project exports.

Review the same source clips with hard cut and overlap, at normal speed with sound, covering at least 2 seconds on either side of the seam. Evaluate motion, spatial state, double images, dialogue completeness, background sound, voice identity and sound/action sync separately. A successful render proves execution, not perceptual continuity. Short overlaps cannot repair penetration, changed character voices or incompatible positions. Independent audio-only offsets/J/L cuts are not exposed by this interface.
