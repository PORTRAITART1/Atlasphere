# seedance-2.5 usage

Full model IDs: `seedance-2.5`.

## Routing and support boundaries

`seedance-2.5` uses video-generation for text, first-frame, first/last-frame, and image/video/audio-reference generation, including audio-only references.

Explicitly set `ratio=adaptive` for first-frame or first/last-frame requests; do not rely on implicit rewriting by different entry points. Prefer `first_frame` over legacy `image`/`input_reference`. Strict frames and ordinary references are mutually exclusive. There is currently no dedicated extension mode; `reference_videos` does not establish extension orchestration.

`seedance-2.5` is the default editing model; use video-editing for editing tasks. Both standalone `edit.py` and `VideoCreator` probe source duration (4–30 seconds), use one source video with `role=video`, and send `seconds=-1` and `ratio=adaptive` automatically. Use `audio_setting=origin` to preserve source audio. Input `seconds` remains an integer; do not put a probed fractional duration in that field. This describes the code adapter, not live account availability. Missing live validation does not mean unavailable and is not grounds for silently switching models.

## Parameters and reference media

These are static capability limits, not live account capabilities or a guarantee that every parameter has been tested. The tool does not enforce every model-specific constraint; check media against this page before submission. Tool defaults are `size=1280x720` and `seconds=4`; omitted `audio`/`resolution`/`ratio` fields are not sent. Table ranges are not automatically filled values, and usage names are not a `mode` parameter. Integer ranges are inclusive, `maxBytes` is in bytes, `totalSeconds` is the total for that role, and `refGroups` aggregates across roles. An unspecified limit does not mean unlimited.

Applies to: `seedance-2.5`.

| Usage (not a request field) | Parameters | Media roles (counts and limits) | Additional constraints |
|---|---|---|---|
| first_frame | `{"audio":{"type":"boolean"},"resolution":{"options":["720p","480p","1080p"],"type":"enum"},"seconds":{"max":30,"min":4,"type":"integer"}}` | `{"first_frame":{"kind":"image","max":1,"maxBytes":31457280,"maxRatio":2.5,"maxSide":6000,"min":1,"minRatio":0.4,"minSide":300}}` | Not specified |
| frames | `{"audio":{"type":"boolean"},"resolution":{"options":["720p","480p","1080p"],"type":"enum"},"seconds":{"max":30,"min":4,"type":"integer"}}` | `{"first_frame":{"kind":"image","max":1,"maxBytes":31457280,"maxRatio":2.5,"maxSide":6000,"min":1,"minRatio":0.4,"minSide":300},"last_frame":{"kind":"image","max":1,"maxBytes":31457280,"maxRatio":2.5,"maxSide":6000,"min":1,"minRatio":0.4,"minSide":300}}` | Not specified |
| reference | `{"audio":{"type":"boolean"},"ratio":{"options":["16:9","9:16","1:1","4:3","3:4","21:9"],"type":"enum"},"resolution":{"options":["720p","480p","1080p"],"type":"enum"},"seconds":{"max":30,"min":4,"type":"integer"}}` | `{"reference_audio":{"kind":"audio","max":10,"maxSeconds":30,"min":0,"minSeconds":2,"totalSeconds":30},"reference_image":{"kind":"image","max":30,"maxBytes":31457280,"maxRatio":2.5,"maxSide":6000,"min":0,"minRatio":0.4,"minSide":300},"reference_video":{"kind":"video","max":10,"maxBytes":209715200,"maxFps":60,"maxPixels":8295044,"maxRatio":2.5,"maxSeconds":30,"maxSide":6000,"min":0,"minFps":24,"minPixels":407696,"minRatio":0.4,"minSeconds":2,"minSide":300,"totalSeconds":30}}` | `{"maxRefs":50,"minRefs":1,"visualRequired":false}` |
| text | `{"audio":{"type":"boolean"},"ratio":{"options":["16:9","9:16","1:1","4:3","3:4","21:9"],"type":"enum"},"resolution":{"options":["720p","480p","1080p"],"type":"enum"},"seconds":{"max":30,"min":4,"type":"integer"}}` | Not specified | Not specified |

Conservative prompt limit: 32000 characters, including reference descriptions; callers must enforce this limit.

## Prompts and audio

Use `Reference map:` and `Image 1`/`Video 1`/`Audio 1` in each array's order; aliases such as `@图片1`/`@视频1`/`@音频1` may appear on the same line. This is a prompt-writing convention: the script does not translate labels, and gateway parser support has not been verified. Do not represent first/last frames as ordinary reference arrays.

Unless the user explicitly requests silence, set `audio=true` for generation modes that support it in the table above and describe ambient/action sounds matching the scene. No narration, dialogue, or music does not mean silence. Set `false` only for explicit silence or a planned replacement soundtrack. Omission does not imply automatic enablement; do not assume audio support for modes without documented evidence. `audio_setting` is only an editing soundtrack option, not evidence of voice, lip-sync, or mixing capabilities. Multi-shot descriptions do not guarantee exact cuts. Follow the [generation Skill](../../SKILL.md#command) for execution and recovery; query existing tasks instead of resubmitting.

## Request examples

These examples establish compatibility with the current schema, routing, and field passthrough only; they do not prove gateway acceptance or that all parameters take effect. Replace the `example.com` placeholder media before execution.

```json
{
  "videos": [
    {
      "model": "seedance-2.5",
      "filename": "seedance-frames.mp4",
      "prompt": "Move naturally from the first frame to the last frame while preserving subject identity.",
      "seconds": 5,
      "resolution": "720p",
      "ratio": "adaptive",
      "first_frame": "https://example.com/first.png",
      "last_frame": "https://example.com/last.png"
    }
  ]
}
```

Ordinary image references may use a fixed aspect ratio (placeholder media; not tested live):

```json
{
  "videos": [
    {
      "prompt": "Reference map:\nImage 1 = @product_front, product front view\nImage 2 = @product_side, product side view\n\nScene:\n5-second premium product showcase in a dark navy studio with restrained electric-blue rim light. Preserve the exact product identity, proportions, materials, and branding from both references. Begin with Image 1 as the stable hero view, transition naturally to reveal the side details represented by Image 2 through coherent camera motion, and end on a clean three-quarter product pose; controlled reflections, subtle haze, no added hands, text, logos, or morphing.",
      "filename": "product-reference-teaser.mp4",
      "model": "seedance-2.5",
      "reference_images": [
        {
          "url": "https://example.com/product-front.png",
          "role": "reference_image",
          "tag": "@product_front"
        },
        {
          "url": "https://example.com/product-side.png",
          "role": "reference_image",
          "tag": "@product_side"
        }
      ],
      "resolution": "720p",
      "ratio": "16:9",
      "seconds": 5
    }
  ]
}
```
