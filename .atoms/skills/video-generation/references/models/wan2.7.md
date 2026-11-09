# wan2.7 usage

Full model IDs: `wan2.7-t2v`, `wan2.7-i2v`, `wan2.7-r2v`, `wan2.7-videoedit`.

## Routing and support boundaries

Full IDs are not interchangeable: `wan2.7-t2v` is text generation, `wan2.7-i2v` is first-frame/first-last-frame generation, `wan2.7-r2v` is ordinary reference generation, and `wan2.7-videoedit` is editing. Use video-generation for generation and video-editing for editing; these routes are allowlisted.

r2v accepts at most 5 images and videos combined; output is limited to 10 seconds when video is included. Separate `reference_audios` are unsupported. Reference images may include `voice_url`, which the tool passes through, but voice, lip-sync, and mixing effects remain unverified.

Omit `ratio` for i2v. Input-driven aspect-ratio behavior has not been tested; the tool still sends the default `size`, whose precedence is unconfirmed. Editing accepts one source video plus at most 4 images and `audio_setting=auto/origin`; full source-format/duration limits are unknown. Account availability and specific parameters have not been tested live.

## Parameters and reference media

These are static capability limits, not live account capabilities or a guarantee that every parameter has been tested. The tool does not enforce every model-specific constraint; check media against this page before submission. Tool defaults are `size=1280x720` and `seconds=4`; omitted `audio`/`resolution`/`ratio` fields are not sent. Table ranges are not automatically filled values, and usage names are not a `mode` parameter. Integer ranges are inclusive, `maxBytes` is in bytes, `totalSeconds` is the total for that role, and `refGroups` aggregates across roles. An unspecified limit does not mean unlimited.

Applies to: `wan2.7-t2v`.

| Usage (not a request field) | Parameters | Media roles (counts and limits) | Additional constraints |
|---|---|---|---|
| text | `{"audio":{"type":"boolean"},"negative_prompt":{"maxLength":500,"type":"text"},"ratio":{"options":["16:9","9:16","1:1","4:3","3:4"],"type":"enum"},"resolution":{"options":["720p","1080p"],"type":"enum"},"seconds":{"max":15,"min":2,"type":"integer"}}` | Not specified | Not specified |

Applies to: `wan2.7-i2v`.

| Usage (not a request field) | Parameters | Media roles (counts and limits) | Additional constraints |
|---|---|---|---|
| first_frame | `{"audio":{"type":"boolean"},"negative_prompt":{"maxLength":500,"type":"text"},"resolution":{"options":["720p","1080p"],"type":"enum"},"seconds":{"max":15,"min":2,"type":"integer"}}` | `{"first_frame":{"kind":"image","max":1,"min":1}}` | Not specified |
| frames | `{"audio":{"type":"boolean"},"negative_prompt":{"maxLength":500,"type":"text"},"resolution":{"options":["720p","1080p"],"type":"enum"},"seconds":{"max":15,"min":2,"type":"integer"}}` | `{"first_frame":{"kind":"image","max":1,"min":1},"last_frame":{"kind":"image","max":1,"min":1}}` | Not specified |

Applies to: `wan2.7-r2v`.

| Usage (not a request field) | Parameters | Media roles (counts and limits) | Additional constraints |
|---|---|---|---|
| reference | `{"audio":{"type":"boolean"},"negative_prompt":{"maxLength":500,"type":"text"},"ratio":{"options":["16:9","9:16","1:1","4:3","3:4"],"type":"enum"},"resolution":{"options":["720p","1080p"],"type":"enum"},"seconds":{"max":15,"min":2,"type":"integer"}}` | `{"reference_image":{"kind":"image","max":5,"min":0,"voice":true},"reference_video":{"kind":"video","max":5,"maxSeconds":10,"min":0,"minSeconds":2}}` | `{"maxRefs":5,"minRefs":1}` |

Applies to: `wan2.7-videoedit`.

| Usage (not a request field) | Parameters | Media roles (counts and limits) | Additional constraints |
|---|---|---|---|
| edit | `{"audio_setting":{"options":["auto","origin"],"type":"enum"},"negative_prompt":{"maxLength":500,"type":"text"},"ratio":{"options":["16:9","9:16","1:1","4:3","3:4"],"type":"enum"},"resolution":{"options":["720p","1080p"],"type":"enum"},"seconds":{"max":15,"min":2,"type":"integer"}}` | `{"reference_image":{"kind":"image","max":4,"min":0},"video":{"kind":"video","max":1,"min":1}}` | Not specified |

Conservative prompt limit: 5000 characters, including reference descriptions; callers must enforce this limit.

## Prompts and audio

Use `Reference map:` and `Image 1`/`Video 1`/`Audio 1` in each array's order, and state each numbered reference's purpose in the prompt. This is a prompt-writing convention: the script does not translate labels, and gateway parser support has not been verified. Do not represent first/last frames as ordinary reference arrays.

Set `audio` explicitly when generated audio is needed; omission does not imply automatic enablement. Do not assume audio support for modes without documented evidence. `audio_setting` is only an editing soundtrack option, not evidence of voice, lip-sync, or mixing capabilities. Multi-shot descriptions do not guarantee exact cuts. Follow the [generation Skill](../../SKILL.md#command) for execution and recovery; query existing tasks instead of resubmitting.

## Request examples

These examples establish compatibility with the current schema, routing, and field passthrough only; they do not prove gateway acceptance or that all parameters take effect. Replace the `example.com` placeholder media before execution.

```json
{
  "videos": [
    {
      "model": "wan2.7-i2v",
      "filename": "wan-first.mp4",
      "prompt": "Preserve the subject from the first frame through a natural continuous action.",
      "seconds": 5,
      "resolution": "720p",
      "first_frame": "https://example.com/first.png"
    }
  ]
}
```

Editing uses a separate entry point (still not tested live):

```json
{
  "edits": [
    {
      "model": "wan2.7-videoedit",
      "filename": "wan-edit.mp4",
      "source_video": "https://example.com/source.mp4",
      "prompt": "Preserve subject motion and change the scene background.",
      "audio_setting": "origin",
      "seconds": 5,
      "resolution": "720p"
    }
  ]
}
```
