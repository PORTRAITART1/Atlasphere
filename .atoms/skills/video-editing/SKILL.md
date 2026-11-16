---
name: video-editing
description: Edit existing videos with local FFmpeg trims and short audio/video overlap joins, or change visuals through a video model. Use video-project for story planning and join decisions, and video-effect for model prompt guidance.
alwaysApply: false
roles:
  - Alex
---

## When to use

Choose the execution path from the requested change:

- **Local trims and joins:** use [local assembly](references/assembly.md). Strongly related, separately rendered continuous clips normally use a short 2-frame video dissolve plus audio crossfade; preserve intentional shot cuts (0 frames). Overlap cannot replace generation continuity. For extension outputs inspect whether the source is already included before concatenating, and avoid repeating a shared boundary frame. Without a BGM request, do not add music; requested BGM normally uses one composition track across clips, preserving required source voices/effects. No model, CDN upload or API credential is needed.
- **Change visual content:** use the generative editing workflow below. Model input and recovery constraints apply only to this path.

`video-project` decides clip order, continuity, trims and join type; `video-editing` executes them. In an existing project, save the timeline and run `video-project/scripts/render.py`, which reuses this skill's assembly core and preserves project receipts. For standalone local clips, use `scripts/assemble.py`; do not create a project just to join files.

## Generative editing

For Seedance prompt preparation, read [video-effect](../video-effect/SKILL.md). Interface selection follows [video-generation](../video-generation/SKILL.md#interface-selection): naming Seedance keeps the unified interface; an explicit native API / official-format choice uses the shared [native contract](../video-generation/references/seedance-native.md) and `video-generation/scripts/seedance/generate.py` with one official root request. Do not pass native `content[]` into `edit.py`. The inputs below apply only to unified editing.

Use this skill when the project needs an existing video to be edited.
Typical cases: change a video's visual style, replace a background, change clothing or product appearance, apply a reference image to a source video, or preserve the original video rhythm/audio while changing visuals.

Do not use this skill for pure text-to-video, image-to-video, keyframe-to-video, or ordinary reference-to-video generation. Use `video-generation` for those.

When directly receiving a named-shot edit in an existing `video/project.json`, use `video-project` to register it while preserving the adopted result. If the project already prepared and registered the run, execute that request and return the result without restarting planning. Use the prepared model request for visual changes; use local assembly for deterministic trims and joins.

Treat “preserve the rest” as an editing constraint to execute and verify, not a demand for a pixel-identical guarantee. Do not stop solely because generative editing may drift; perform the authorized edit and report actual defects. Ask only when an unresolved target identity materially changes the requested replacement.

Read the [selected model reference](../video-generation/references/models/index.md) and [request and recovery limits](../video-generation/SKILL.md#command) before preparing an edit. Model-specific source duration, image-count and audio constraints live there. Do not use full secret-bearing config reads, paid capability probes or unapproved retries. No dynamic capability query is implemented.

## Task boundary

Execute the prepared edit within the caller’s authorization. For standalone acceptance and correction limits read [single-call completion](../video-project/references/standalone.md), without creating a project. Existing projects retain their round policy. Return observed results and recoverable task IDs; do not start a content-retake loop.

## Generative command

Select the registered `Terminal.run` command through structured tool calling to run `scripts/edit.py` from this Skill directory. Use the absolute script path derived from this `SKILL.md`, keep the current working directory, pass the request as stdin JSON, and set `run_in_background` to `true`.
Do not use shell pipes, output redirection, text parsing with `grep`, `cut`, `jq`, or similar tools, or `|| true` to mask failures.

After Terminal returns a `tab_id`, continue other runnable work. If none remains, call `Sleep.sleep` with `duration_seconds=300` as the only tool call; it wakes when the background task completes. Do not poll `Terminal.read_tab` while the tab is running. When notified, call `Terminal.read_tab(tab_id)` until `has_more` is false and read the final `completed.result` event. Do not rerun the script to check progress.

## Generative inputs

- `edits`: JSON array of video edit requests. Submit at most 50 items per script call; split larger workloads across calls.
- `prompt`: edit instruction. State what should change and what should stay the same.
- `filename`: logical output name with extension such as `.mp4`.
- `source_video`: required source video. Use an http(s) URL, supported data URI, or gs:// URI. Prefer a CDN/HTTP URL.
- `model`: optional. Respect an explicit user model; otherwise select `seedance-2.5` (also the runtime default). Use another supported model only after confirmed Seedance unavailability, not because of stale documentation or a local request error. Access/quota/policy denials and unknown tasks obey the linked stop/recovery rules. Read the selected entry in the [model index](../video-generation/references/models/index.md).
- `seconds`: optional integer, defaults to 4. Seedance 2.5 probes the source (4–30 seconds), sends `-1` and forces `ratio: adaptive` to preserve source duration/aspect. Other models receive the supplied duration; verify their limits.
- `reference_images`: optional references for style, outfit, product, object, or background edits.
- `reference_audios`: optional references for models/channels that support audio references.
- `resolution`: optional resolution level such as `720p`, `1080p`, or `4k`.
- `ratio`: optional aspect ratio such as `16:9`, `9:16`, or `1:1`. Seedance uses `adaptive`; other models receive the supplied ratio.
- `audio_setting`: optional. Use `origin` to keep input video audio when supported; use `auto` to let the model decide.
- `negative_prompt`: optional elements to avoid.

Reference image/audio item fields:

- `url`: required. http(s) URL, supported data URI / gs:// URI, or absolute local path.
- `role`: optional. For edit reference images, usually `reference_image`, `style`, or omitted.
- `tag`: optional prompt binding tag such as `@outfit`.

## Generative returns

Each result item may include:

- `status`
- `filename`
- `url`
- `path`
- `absolute_path`
- `message`
- `model`
- `size`
- `seconds`

## Generative rules / constraints

- `source_video` is required and maps to OneAPI `reference_videos: [{url, role: "video"}]`.
- Do not use local filesystem paths for `source_video`; publish/upload the video first and pass the resulting URL.
- Use exactly one source video per edit request. For source-preserving recreation, bind the actual source/range and every character/product reference needed in that unit; describe both replacements and protected content.
- When source audio must be preserved, use `audio_setting: "origin"` and verify the result; if needed, restore the matching original track via the existing composition path, rather than generating replacement BGM.
- `filename` is a logical identifier, not a guaranteed local file path.
- Use the returned CDN `url` directly in project code.
- This script is for internal asset creation after `todo.md`, not for end-user runtime video editing.
- If the user wants in-app video editing, implement it through backend AI APIs with `client.ai.genvideo(...)` and `reference_videos[].role = "video"`.

## Native Terminal tool-call example

Select `Terminal.run` through structured tool calling, set `run_in_background` to `true`, and pass the following shell text as its `cmd` argument. Do not emit this example as assistant text.

```bash
python "/absolute/path/to/.atoms/skills/video-editing/scripts/edit.py" <<'JSON'
{
  "edits": [
    {
      "prompt": "Change the background to a snowy mountain scene while preserving the original subject motion and camera rhythm",
      "filename": "snow-mountain-edit.mp4",
      "source_video": "https://example.com/source.mp4",
      "reference_images": [
        {
          "url": "https://example.com/snow-mountain.jpg",
          "role": "reference_image"
        }
      ],
      "audio_setting": "origin"
    }
  ]
}
JSON
```
