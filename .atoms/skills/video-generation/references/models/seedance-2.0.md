# seedance-2.0 usage

Full model IDs: `msl-seedance-2.0-mini`, `msl-seedance-2.0`, `msl-seedance-2.0-fast`, `seedance-2.0-fast`, `seedance-2.0`.

## Routing and support boundaries

`seedance-2.0` and `seedance-2.0-fast` use video-generation for text, first-frame, first/last-frame, and image/video/audio-reference generation. Models with the `msl-` prefix are not in the current tool allowlist; do not change prefixes to guess availability.

Explicitly pass `ratio=adaptive` for first-frame or first/last-frame generation; the script does not convert it automatically. Ordinary references may use a fixed aspect ratio. Strict frames and ordinary references are mutually exclusive. Audio references require an image or video; do not apply the 2.5 audio-only rule. The full 2.0 resolution declaration includes `4k`, while mini/fast do not; do not infer other differences.

`seedance-2.0` is allowlisted for editing, but model-specific editing parameters remain unconfirmed, so there is no confirmed request template. The fast variant is not allowlisted for editing. Dedicated extension is not connected. Account availability and specific parameters have not been tested live.

## Parameters and reference media

These are static capability limits, not live account capabilities or a guarantee that every parameter has been tested. The tool does not enforce every model-specific constraint; check media against this page before submission. Tool defaults are `size=1280x720` and `seconds=4`; omitted `audio`/`resolution`/`ratio` fields are not sent. Table ranges are not automatically filled values, and usage names are not a `mode` parameter. Integer ranges are inclusive, `maxBytes` is in bytes, `totalSeconds` is the total for that role, and `refGroups` aggregates across roles. An unspecified limit does not mean unlimited.

Applies to: `msl-seedance-2.0-mini`, `msl-seedance-2.0-fast`, `seedance-2.0-fast`.

| Usage (not a request field) | Parameters | Media roles (counts and limits) | Additional constraints |
|---|---|---|---|
| first_frame | `{"audio":{"type":"boolean"},"resolution":{"options":["720p","480p"],"type":"enum"},"seconds":{"max":15,"min":4,"type":"integer"}}` | `{"first_frame":{"kind":"image","max":1,"maxBytes":31457280,"maxRatio":2.5,"maxSide":6000,"min":1,"minRatio":0.4,"minSide":300}}` | Not specified |
| frames | `{"audio":{"type":"boolean"},"resolution":{"options":["720p","480p"],"type":"enum"},"seconds":{"max":15,"min":4,"type":"integer"}}` | `{"first_frame":{"kind":"image","max":1,"maxBytes":31457280,"maxRatio":2.5,"maxSide":6000,"min":1,"minRatio":0.4,"minSide":300},"last_frame":{"kind":"image","max":1,"maxBytes":31457280,"maxRatio":2.5,"maxSide":6000,"min":1,"minRatio":0.4,"minSide":300}}` | Not specified |
| reference | `{"audio":{"type":"boolean"},"ratio":{"options":["16:9","9:16","1:1","4:3","3:4","21:9"],"type":"enum"},"resolution":{"options":["720p","480p"],"type":"enum"},"seconds":{"max":15,"min":4,"type":"integer"}}` | `{"reference_audio":{"kind":"audio","max":3,"maxSeconds":15,"min":0,"minSeconds":2,"totalSeconds":15},"reference_image":{"kind":"image","max":9,"maxBytes":31457280,"maxRatio":2.5,"maxSide":6000,"min":0,"minRatio":0.4,"minSide":300},"reference_video":{"kind":"video","max":3,"maxBytes":209715200,"maxFps":60,"maxPixels":8295044,"maxRatio":2.5,"maxSeconds":15,"maxSide":6000,"min":0,"minFps":24,"minPixels":407696,"minRatio":0.4,"minSeconds":2,"minSide":300,"totalSeconds":15}}` | `{"maxRefs":15,"minRefs":1,"visualRequired":true}` |
| text | `{"audio":{"type":"boolean"},"ratio":{"options":["16:9","9:16","1:1","4:3","3:4","21:9"],"type":"enum"},"resolution":{"options":["720p","480p"],"type":"enum"},"seconds":{"max":15,"min":4,"type":"integer"}}` | Not specified | Not specified |

Applies to: `msl-seedance-2.0`, `seedance-2.0`.

| Usage (not a request field) | Parameters | Media roles (counts and limits) | Additional constraints |
|---|---|---|---|
| first_frame | `{"audio":{"type":"boolean"},"resolution":{"options":["720p","480p","1080p","4k"],"type":"enum"},"seconds":{"max":15,"min":4,"type":"integer"}}` | `{"first_frame":{"kind":"image","max":1,"maxBytes":31457280,"maxRatio":2.5,"maxSide":6000,"min":1,"minRatio":0.4,"minSide":300}}` | Not specified |
| frames | `{"audio":{"type":"boolean"},"resolution":{"options":["720p","480p","1080p","4k"],"type":"enum"},"seconds":{"max":15,"min":4,"type":"integer"}}` | `{"first_frame":{"kind":"image","max":1,"maxBytes":31457280,"maxRatio":2.5,"maxSide":6000,"min":1,"minRatio":0.4,"minSide":300},"last_frame":{"kind":"image","max":1,"maxBytes":31457280,"maxRatio":2.5,"maxSide":6000,"min":1,"minRatio":0.4,"minSide":300}}` | Not specified |
| reference | `{"audio":{"type":"boolean"},"ratio":{"options":["16:9","9:16","1:1","4:3","3:4","21:9"],"type":"enum"},"resolution":{"options":["720p","480p","1080p","4k"],"type":"enum"},"seconds":{"max":15,"min":4,"type":"integer"}}` | `{"reference_audio":{"kind":"audio","max":3,"maxSeconds":15,"min":0,"minSeconds":2,"totalSeconds":15},"reference_image":{"kind":"image","max":9,"maxBytes":31457280,"maxRatio":2.5,"maxSide":6000,"min":0,"minRatio":0.4,"minSide":300},"reference_video":{"kind":"video","max":3,"maxBytes":209715200,"maxFps":60,"maxPixels":8295044,"maxRatio":2.5,"maxSeconds":15,"maxSide":6000,"min":0,"minFps":24,"minPixels":407696,"minRatio":0.4,"minSeconds":2,"minSide":300,"totalSeconds":15}}` | `{"maxRefs":15,"minRefs":1,"visualRequired":true}` |
| text | `{"audio":{"type":"boolean"},"ratio":{"options":["16:9","9:16","1:1","4:3","3:4","21:9"],"type":"enum"},"resolution":{"options":["720p","480p","1080p","4k"],"type":"enum"},"seconds":{"max":15,"min":4,"type":"integer"}}` | Not specified | Not specified |

Conservative prompt limit: 32000 characters, including reference descriptions; callers must enforce this limit.

## Prompts and audio

Use `Reference map:` and `Image 1`/`Video 1`/`Audio 1` in each array's order; aliases such as `@图片1`/`@视频1`/`@音频1` may appear on the same line. This is a prompt-writing convention: the script does not translate labels, and gateway parser support has not been verified. Do not represent first/last frames as ordinary reference arrays.

Set `audio` explicitly when generated audio is needed; omission does not imply automatic enablement. Do not assume audio support for modes without documented evidence. `audio_setting` is only an editing soundtrack option, not evidence of voice, lip-sync, or mixing capabilities. Multi-shot descriptions do not guarantee exact cuts. Follow the [generation Skill](../../SKILL.md#command) for execution and recovery; query existing tasks instead of resubmitting.

## Request examples

These examples establish compatibility with the current schema, routing, and field passthrough only; they do not prove gateway acceptance or that all parameters take effect. Replace the `example.com` placeholder media before execution.

```json
{
  "videos": [
    {
      "model": "seedance-2.0-fast",
      "filename": "seedance-reference.mp4",
      "prompt": "Reference map:\nImage 1 = @图片1, subject identity reference\n\nScene: The subject in @图片1 slowly turns around in a continuous shot.",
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
