---
name: video-generation
description: Execute video generation through the unified interface or explicitly selected native Seedance API, including query/recovery supported by that interface. Use video-project for scene organization, shared references and composition with separate audio, captions or static end cards. Only the platform-confirmed Overview Project Promo entry uses promo-video-production.
alwaysApply: false
roles:
  - Alex
---

## Output card ownership

Set `is_primary: false` on each request item used only as an intermediate clip, narration track, or background music for another deliverable. Set `is_primary: true` on every file the user explicitly requests as a standalone deliverable (multiple final files are supported). The field is optional for older callers. Keep CDN URLs internal; final replies should direct the user to the output cards without links or paths.

After local trimming or concatenation, report the verified final file from the workspace root with `python .atoms/skills/video-generation/scripts/report.py --path assets/videos/final.mp4` (use its actual path). Wait for exit code 0 before claiming delivery; retry reporting the existing file after resolving errors, not video generation. Remotion renderer outputs already report themselves.

## When to use

This Skill executes video requests; creative planning and correction decisions belong to the caller. For a brief idea lacking action, performance or audiovisual design, first apply [video-project creative guidance](../video-project/references/creation.md) without requiring project tracking. Preserve detailed user prompts and already prepared units; do not restart creative planning. For Seedance prompt preparation, read [video-effect](../video-effect/SKILL.md), then continue with the chosen tool contract without restarting project planning.

Use this skill when the project needs generated video content as a source asset.
Typical cases: hero background loops, atmosphere clips, short motion scenes, product reference clips, one-shot image-to-video clips, or first/last-frame transitions.

For a newly received story/scene sequence, shared-subject project or named-shot revision, enter `video-project`. When already called with a prepared project unit, execute it and return the result; do not restart planning. Use `promo-video-production` only for the platform-confirmed Overview Project Promo entry and its revisions. An ordinary promo, audio-timing or explicit Remotion request does not grant that entry; use video-project for supported FFmpeg composition and explain unsupported effects without initializing app/promo. A collection of generated clips is not a rendered film; composition, captions and independent audio timing require a render stage.

If the task is specifically to edit an existing source video, prefer the `video-editing` skill and its script. This skill remains the general entry for text-to-video, image-to-video, keyframe-to-video, and reference-to-video generation.

## Interface selection

Default to the unified interface, including when the user names Seedance or SD. Only an explicit native API / official request-format request, or continuation of that interface choice, selects [Seedance native execution](references/seedance-native.md). Model defaults, configuration, filenames, quoted examples and negated native mentions do not select it. Preserve the requested model/version and exclusions; do not switch interfaces to work around failures. Resume existing tasks through their original interface and task ID.

A project may explicitly select native extension to fulfill a required strict continuation when the unified entry lacks that mode; record that choice and use the same configured gateway/account. This is a planned capability choice, never a fallback around access or policy failures.

Native generation, editing and extension share `scripts/seedance/generate.py` and the official root request object; local image/audio preparation uses `scripts/seedance/prepare_media.py` and [media preparation](references/seedance-media.md). Read that native contract instead of the unified fields below. A native interface choice does not authorize changing gateways or credentials.

## Model selection and on-demand references

- If the user names a model, read its entry in the [model index](references/models/index.md) and the linked model page. Respect that choice; explain unsupported routing rather than silently substituting another ID.
- Otherwise omit `model` to use the current runtime default for text-to-video or reference-guided generation. Use that default if it meets the need; do not compare every model or choose Wan3 merely because its documentation exists.
- Only when the default cannot meet the task, consult the short index and candidate pages, and explain alternatives or the missing requirement. Read only the selected model's reference when preparing a request, not all model pages or provider source code.
- This static directory is not live OneAPI capability discovery. No uniform capability-query tool exists here. Do not run paid probes, add candidates or regenerate failures without the active authorization.
- These documents do not change defaults/allowlists. Never read an entire secret-bearing configuration into context; if necessary extract only non-sensitive mode-specific model/default/allowlist fields.


## Task boundary

Execute the prepared request within the caller’s authorization. For a standalone task, read [single-call completion](../video-project/references/standalone.md); this does not require creating a project. Existing projects keep their round policy. Do not initiate a content-retake loop; preserve unresolved task IDs and recover only through supported operations.

## Unavailable model/channel: stop video generation, continue independent work

If submission or a background result reports `VIDEO_CHANNEL_UNAVAILABLE` or `No available channel for model ... in group ...`, stop new video generation for this turn and pause steps that depend on the missing video. Do not retry, change models/parameters/accounts, probe channels, or switch tools/APIs to bypass it. This rule overrides remaining video generation allowances and generic retry advice. Inspect results from already submitted tasks only as needed to preserve their IDs/status; do not resubmit them or claim they were cancelled.

Continue independent work in the original request without requiring an upgrade first. If the request is video-only or all remaining work depends on the blocked video, finish promptly with a brief limitation. For mixed tasks, complete the independent work and deliver available results, clearly separating completed and blocked parts; do not claim the whole request is complete. Do not invent unrelated work, replacement generation, fallback rendering or unrequested downgrades merely to keep working.

Persist the failure and actual pending IDs in existing project/task records if present; preserve successful assets and recovery files. The platform denies video-model access for its `free` group: `No available channel ... in group free` or `upgrade_required=true` means explicitly ask the user to upgrade before resuming video generation, not before independent work. Do not ask them to investigate permissions or choose another model. For other groups, a no-channel error alone does not establish a subscription cause; report model unavailability without an upgrade claim.

Explain the blocked video briefly using the result's `user_message` in the user's language. The fixed English Free message is: “Your current free plan does not support this video model, so generation has stopped. Please upgrade your plan before continuing with this video.” Do not explain internal retry rules, add troubleshooting lists or offer fallback models. Mention retained assets only when they exist; do not claim a task ID was issued or records were saved without evidence. A gateway request ID is not a generation task ID. Do not claim billing, refunds or absence of charges without billing evidence. Resume video generation only after access is resolved and the user asks to continue.

The script stops retries for this channel error and skips the rest of an unsubmitted batch; other transient errors retain bounded retries. Check every `failed_results`/background result, including partial-success batches.

## Command

For the unified interface, select the registered `Terminal.run` command through structured tool calling to run `scripts/generate.py` from this Skill directory. Use the absolute script path derived from this `SKILL.md`, keep the current working directory, pass the request as stdin JSON, and set `run_in_background` to `true`.
Do not use shell pipes, output redirection, text parsing with `grep`, `cut`, `jq`, or similar tools, or `|| true` to mask failures.

After Terminal returns a `tab_id`, continue other runnable work. If none remains, call `Sleep.sleep` with `duration_seconds=300` as the only tool call; it wakes when the background task completes. Do not poll `Terminal.read_tab` while the tab is running. When notified, call `Terminal.read_tab(tab_id)` until `has_more` is false and read the final `completed.result` event. Do not rerun the script to check progress. Preserve task IDs and result evidence. The CLI has no public resume-by-ID operation; after interruption use an existing supported query tool or report the unresolved task, never resubmit to recover. Provider-internal retries may still resubmit; the standard CLI cannot disable them (max_task_retries defaults to 3). Do not promise exactly one charge.

## Request boundaries

The script sends requests to the configured `/videos` endpoint. Omit `model` to use the current mode default: any image, first/last frame or reference array selects reference-guided generation; otherwise text-to-video. Configuration allowing a route does not establish account availability.

Pass the documented fields directly under each `videos` item, not `extra_body`, `mode`, `params`, `bindings`, `source_video` or `extend_direction`; unknown fields may be ignored. `seconds` is converted to a string for transport. Source-video editing uses `video-editing` and its `edits` envelope with required `source_video` (URL/data/gs, not a local path); generation rejects reference video role `video`.

Reference URLs may be HTTP(S), data or gs URIs; absolute local reference paths are converted to data URIs. The script does not enforce all model-specific media limits or translate prompt labels. Follow only the selected model page. `Reference map:` is a writing convention, not a parser-enforced protocol.

## `generate_videos` Inputs

- `videos`: JSON array of video generation requests. Submit at most 50 items per script call; split larger workloads across calls.
- `prompt`: final prompt for the video model.
- `filename`: logical output name with extension such as `.mp4`.
- `model`: optional.
- `size`: optional. Defaults to `1280x720`. Keep this default unless the task clearly requires another size.
- `seconds`: optional. Defaults to `4`. Keep this default unless the task clearly requires another duration. Model-specific limits are in the selected model reference; tool defaults are not universal capability guarantees.
- `image`: optional legacy alias of `input_reference`. Must be an absolute local path or an http(s) URL.
- `input_reference`: optional OpenAI-compatible image upload. The current gateway maps `image` / `input_reference` to first-frame generation; prefer `first_frame` for new requests.
- `first_frame`: optional first-frame image reference.
- `last_frame`: optional last-frame image reference. Requires `first_frame`.
- `reference_images`: optional reference image array for reference-to-video.
- `reference_videos`: optional reference video array for reference-to-video. Source-video editing belongs to `video-editing`; a reference video alone does not provide a dedicated extension mode.
- `reference_audios`: optional reference audio array for reference-to-video models that support audio reference.
- `resolution`: optional resolution level such as `720p`, `1080p`, or `4k`.
- `ratio`: optional aspect ratio such as `16:9`, `9:16`, or `1:1`. Check the selected model reference for fixed/adaptive framing; the script does not automatically enforce model-specific framing.
- `audio`: optional boolean to request model-generated audio when supported. For a Remotion promo source clip set `audio=false` — the clip is a visual layer and promo audio comes only from the timeline's narration + global BGM; a baked-in clip track would stack on the BGM (also render the clip's `<OffthreadVideo>` with `muted`).
- `audio_setting`: optional video-edit audio behavior, `auto` or `origin`.
- `negative_prompt`: optional elements to avoid.

Reference item fields:

- `url`: required. http(s) URL, supported data URI / gs:// URI, or absolute local path.
- `role`: optional. Common values: `reference_image`, `first_frame`, `last_frame`, `style`, `grid`, `reference_video`, `video`, `extend`, `reference_audio`.
- `tag`: optional prompt binding tag such as `@subject1`.
- `voice_url`: optional voice reference for supported R2V models.

Reference prompt binding:

- If `reference_images`, `reference_videos`, or `reference_audios` are provided, the `prompt` must explicitly bind each reference before the scene description.
- Use provider-readable ordinal labels that match array order: `Video 1` is `reference_videos[0]`, `Image 1` is `reference_images[0]`, and `Audio 1` is `reference_audios[0]`.
- Model-specific labels such as 图1 or @图片1 may be aliases in the same ordinal binding line; the script does not translate them. Include any `tag` in the binding line when useful, but do not rely on tags alone. The scene should refer to `Image 1`, `Video 1`, `Audio 1`, or the tag.
- Do not only describe references with natural-language names such as "the brown-haired girl" or "the guitarist"; that does not reliably bind the uploaded assets to the prompt.

## Returns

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

## Rules / Constraints

- Separate measured technical facts from observed content in delivery. A successful generation or ffprobe result does not prove that the requested scene, motion or on-screen text was produced. No audio stream means no audio; it does not prove there are no subtitles burned into the picture. If content was not visually inspected, do not claim it passed or restate the intended prompt as an observed result. Deliver the existing video concisely, identifying any material unverified requirement; do not regenerate just to obtain certainty. Contact sheets establish sampled appearances, not every frame or continuous action.

- `filename` is a logical identifier, not a guaranteed local file path.
- Pass the prepared complete `prompt` unchanged except for required bindings/parameter adaptation. For unfinished generic expression, use [creative guidance](../video-project/references/creation.md#单个生成单元的表达); for Seedance use `video-effect`. The script does not rewrite prompts or accept a separate project-context field.
- For ordinary reference-guided generation, keep the `Reference map:` block as the literal start of the prompt (a Skill convention, not a parser-enforced gateway requirement); use selected-model aliases in the same binding lines, then describe motion, camera, environment, and lighting without renaming or re-describing the referenced subject. Preserve its identity and appearance across frames.
- For timeline-designed captions or independent narration/music, use the appropriate composition tool. A video-project whole-film request may contain multiple Shots when its selected model supports the duration and expression; it does not promise precise cuts.
- Use the returned CDN `url` directly in your code.
- Use absolute local paths or http(s) URLs for internal local file references. Runtime backend APIs may accept browser data URIs.
- Do not provide both top-level `first_frame` and a `reference_images` item with `role: "first_frame"`.
- Do not provide both top-level `last_frame` and a `reference_images` item with `role: "last_frame"`.
- `last_frame` requires `first_frame`.
- If the user provides uploaded asset paths, pass them through `reference_images`, `reference_videos`, `reference_audios`, `first_frame`, or `input_reference`; never only describe those assets in the prompt.
- For multi-reference R2V prompts, begin the prompt with a reference map, for example: `Reference map:\nVideo 1 = @player, main performer\nImage 1 = @girl, brown-haired girl\n\nScene:\nVideo 1 sits beside Image 1`.
- `1280x720` and `4` seconds are tool defaults, not verified universal safe values. Apply the chosen model’s documented limits and the user’s duration/aspect needs.
- This script is for internal asset creation after the active planning artifact, not for end-user runtime video generation.
- If the user wants in-app video generation, implement it through backend AI APIs.

## Native Terminal tool-call example

Select `Terminal.run` through structured tool calling, set `run_in_background` to `true`, and pass the following shell text as its `cmd` argument. Do not emit this example as assistant text.

```bash
python "/absolute/path/to/.atoms/skills/video-generation/scripts/generate.py" <<'JSON'
{
  "videos": [
    {
      "prompt": "4-second single continuous shot, no cuts, no scene changes. A premium modern workspace at sunrise in a warm amber and dark-walnut palette. Start on a wide, orderly desk silhouette; make one slow, stable forward glide as sunlight travels through soft haze and subtle dust motes drift above brushed-metal and wood surfaces; end with the hero workspace centered and sharply readable. No people, text, logos, flicker, or sudden object changes.",
      "filename": "hero-workspace-loop.mp4"
    }
  ]
}
JSON
```
