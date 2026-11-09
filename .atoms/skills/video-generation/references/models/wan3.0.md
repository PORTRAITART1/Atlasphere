# wan3.0 usage

Full model IDs: `wan3.0-video`, `wan3.0-video-prime`.

## Routing and support boundaries

Use video-generation for text, first-frame, first/last-frame, and ordinary image/video/audio-reference generation. Both IDs are allowlisted for generation. The current tool does not support dedicated editing or extension; a video reference does not extend the source clip. Quality, speed, and price differences between the variants remain unconfirmed.

Strict first/last frames and ordinary references are mutually exclusive. Input videos total at most 15 seconds; input video plus output totals at most 30 seconds. Output at 30fps is a capability declaration, not a current `fps` parameter. There are no smart-duration, seed, watermark, or prompt-rewriting switches.

Validation covers only `wan3.0-video` generation and media decoding for 5/10-second image references and 5-second video references. Audio listening, full 24-second output, multi-shot cuts, all reference combinations, and strict first/last frames remain unverified. The prime variant has not been tested live.

## Parameters and reference media

These are static capability limits, not live account capabilities or a guarantee that every parameter has been tested. The tool does not enforce every model-specific constraint; check media against this page before submission. Tool defaults are `size=1280x720` and `seconds=4`; omitted `audio`/`resolution`/`ratio` fields are not sent. Table ranges are not automatically filled values, and usage names are not a `mode` parameter. Integer ranges are inclusive, `maxBytes` is in bytes, `totalSeconds` is the total for that role, and `refGroups` aggregates across roles. An unspecified limit does not mean unlimited.

Applies to: `wan3.0-video`, `wan3.0-video-prime`.

| Usage (not a request field) | Parameters | Media roles (counts and limits) | Additional constraints |
|---|---|---|---|
| first_frame | `{"audio":{"type":"boolean"},"ratio":{"options":["adaptive","16:9","9:16","1:1","4:3","3:4"],"type":"enum"},"resolution":{"options":["480p","720p","1080p"],"type":"enum"},"seconds":{"max":30,"min":2,"type":"integer"}}` | `{"first_frame":{"kind":"image","max":1,"maxBytes":20971520,"maxRatio":8,"maxSide":8000,"mimes":["image/jpeg","image/png","image/webp","image/bmp"],"min":1,"minRatio":0.125,"minSide":240,"opaque":true}}` | `{"maxInputOutputSeconds":30,"maxPrompt":20000}` |
| frames | `{"audio":{"type":"boolean"},"ratio":{"options":["adaptive","16:9","9:16","1:1","4:3","3:4"],"type":"enum"},"resolution":{"options":["480p","720p","1080p"],"type":"enum"},"seconds":{"max":30,"min":2,"type":"integer"}}` | `{"first_frame":{"kind":"image","max":1,"maxBytes":20971520,"maxRatio":8,"maxSide":8000,"mimes":["image/jpeg","image/png","image/webp","image/bmp"],"min":1,"minRatio":0.125,"minSide":240,"opaque":true},"last_frame":{"kind":"image","max":1,"maxBytes":20971520,"maxRatio":8,"maxSide":8000,"mimes":["image/jpeg","image/png","image/webp","image/bmp"],"min":1,"minRatio":0.125,"minSide":240,"opaque":true}}` | `{"maxInputOutputSeconds":30,"maxPrompt":20000}` |
| reference | `{"audio":{"type":"boolean"},"ratio":{"options":["adaptive","16:9","9:16","1:1","4:3","3:4"],"type":"enum"},"resolution":{"options":["480p","720p","1080p"],"type":"enum"},"seconds":{"max":30,"min":2,"type":"integer"}}` | `{"reference_audio":{"kind":"audio","max":5,"maxBytes":15728640,"maxSeconds":15,"mimes":["audio/wav","audio/x-wav","audio/mpeg","audio/mp3"],"min":0,"minSeconds":1,"totalSeconds":15},"reference_image":{"kind":"image","max":10,"maxBytes":20971520,"maxRatio":8,"maxSide":8000,"mimes":["image/jpeg","image/png","image/webp","image/bmp"],"min":0,"minRatio":0.125,"minSide":240,"opaque":true},"reference_video":{"kind":"video","max":5,"maxBytes":104857600,"maxRatio":8,"maxSeconds":15,"maxSide":4096,"mimes":["video/mp4","video/quicktime"],"min":0,"minFps":16,"minRatio":0.125,"minSeconds":1,"minSide":240,"totalSeconds":15}}` | `{"maxInputOutputSeconds":30,"maxPrompt":20000,"maxRefs":20,"minRefs":1}` |
| text | `{"audio":{"type":"boolean"},"ratio":{"options":["adaptive","16:9","9:16","1:1","4:3","3:4"],"type":"enum"},"resolution":{"options":["480p","720p","1080p"],"type":"enum"},"seconds":{"max":30,"min":2,"type":"integer"}}` | Not specified | `{"maxInputOutputSeconds":30,"maxPrompt":20000}` |

Conservative prompt limit: 20000 characters, including reference descriptions; callers must enforce this limit.

## Prompts and audio

Use labels `图1`/`视频1`/`音频1`; write `Image 1 = 图1`, `Video 1 = 视频1`, and `Audio 1 = 音频1` in `Reference map:`, then use the same labels to describe actions. This is a prompt-writing convention: the script does not translate labels, and gateway parser support has not been verified. Do not represent first/last frames as ordinary reference arrays.

Set `audio` explicitly when generated audio is needed; omission does not imply automatic enablement. Do not assume audio support for modes without documented evidence. `audio_setting` is only an editing soundtrack option, not evidence of voice, lip-sync, or mixing capabilities. Multi-shot descriptions do not guarantee exact cuts. Follow the [generation Skill](../../SKILL.md#command) for execution and recovery; query existing tasks instead of resubmitting.

## Request examples

These examples establish compatibility with the current schema, routing, and field passthrough only; they do not prove gateway acceptance or that all parameters take effect. Replace the `example.com` placeholder media before execution.

```json
{
  "videos": [
    {
      "model": "wan3.0-video",
      "filename": "wan-reference.mp4",
      "prompt": "Reference map:\nImage 1 = 图1, red paper boat identity reference\n\nScene: The paper boat in 图1 drifts slowly in a continuous shot.",
      "seconds": 5,
      "resolution": "720p",
      "ratio": "16:9",
      "reference_images": [
        {
          "url": "https://example.com/reference.png",
          "role": "reference_image"
        }
      ]
    }
  ]
}
```

Ordinary video reference (not dedicated editing/extension; check input duration limits first):

```json
{
  "videos": [
    {
      "model": "wan3.0-video",
      "filename": "wan-video-reference.mp4",
      "prompt": "Reference map:\nVideo 1 = 视频1, subject and water-surface reference\n\nScene: Generate a new continuous shot using the paper boat identity and water state from 视频1, without promising strict extension of the source clip.",
      "seconds": 5,
      "resolution": "720p",
      "ratio": "16:9",
      "reference_videos": [
        {
          "url": "https://example.com/reference.mp4",
          "role": "reference_video"
        }
      ]
    }
  ]
}
```
