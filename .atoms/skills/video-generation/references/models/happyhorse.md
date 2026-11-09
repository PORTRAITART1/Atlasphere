# HappyHorse usage

Full model IDs: `happyhorse-1.0-t2v`, `happyhorse-1.0-i2v`, `happyhorse-1.0-r2v`, `happyhorse-1.0-video-edit`, `happyhorse-1.1-t2v`, `happyhorse-1.1-i2v`, `happyhorse-1.1-r2v`.

## Entry points and support boundaries

The current tool allowlist supports happyhorse-1.1-t2v text generation and happyhorse-1.1-r2v image references through video-generation, and happyhorse-1.0-video-edit through video-editing. The 1.0-t2v/i2v/r2v and 1.1-i2v IDs are not currently allowed; do not substitute versions or suffixes.

r2v accepts 1–9 images, with no video/audio references. i2v uses one first frame and no last frame. Editing accepts one source video and up to five images, with audio_setting=auto/origin. Following source aspect/duration is a capability claim: the tool still sends size=1280x720 and seconds=4 by default, and precedence has not been tested. Do not treat generation ranges as editing limits. Account availability and individual parameters have not been verified live.

## Parameters and references

These are static capability constraints, not a guarantee of live account access or tested parameters. The tool does not enforce every model-specific check; validate inputs against this page before submission. Tool defaults are size=1280x720 and seconds=4; omitted audio/resolution/ratio fields are not sent. Table ranges are not automatically populated defaults, and usage labels are not a mode parameter. Integer ranges include endpoints; maxBytes is in bytes, totalSeconds sums one reference role, and refGroups sums across roles. An unspecified limit does not mean unlimited.

Applicable IDs: `happyhorse-1.0-t2v`, `happyhorse-1.1-t2v`.

| Usage (not a request field) | Parameter values | Reference roles (counts and constraints) | Additional constraints |
|---|---|---|---|
| text | `{"audio":{"type":"boolean"},"ratio":{"options":["16:9","9:16","1:1","4:3","3:4","4:5","5:4","9:21","21:9"],"type":"enum"},"resolution":{"options":["720p","480p","1080p"],"type":"enum"},"seconds":{"max":15,"min":3,"type":"integer"}}` | Not specified | Not specified |

Applicable IDs: `happyhorse-1.0-i2v`, `happyhorse-1.1-i2v`.

| Usage (not a request field) | Parameter values | Reference roles (counts and constraints) | Additional constraints |
|---|---|---|---|
| first_frame | `{"audio":{"type":"boolean"},"resolution":{"options":["720p","480p","1080p"],"type":"enum"},"seconds":{"max":15,"min":3,"type":"integer"}}` | `{"first_frame":{"kind":"image","max":1,"min":1}}` | Not specified |

Applicable IDs: `happyhorse-1.0-r2v`, `happyhorse-1.1-r2v`.

| Usage (not a request field) | Parameter values | Reference roles (counts and constraints) | Additional constraints |
|---|---|---|---|
| reference | `{"audio":{"type":"boolean"},"ratio":{"options":["16:9","9:16","1:1","4:3","3:4","4:5","5:4","9:21","21:9"],"type":"enum"},"resolution":{"options":["720p","480p","1080p"],"type":"enum"},"seconds":{"max":15,"min":3,"type":"integer"}}` | `{"reference_image":{"kind":"image","max":9,"min":1}}` | Not specified |

Applicable IDs: `happyhorse-1.0-video-edit`.

| Usage (not a request field) | Parameter values | Reference roles (counts and constraints) | Additional constraints |
|---|---|---|---|
| edit | `{"audio_setting":{"options":["auto","origin"],"type":"enum"}}` | `{"reference_image":{"kind":"image","max":5,"min":0},"video":{"kind":"video","max":1,"min":1}}` | Not specified |

Conservative prompt limit: 32,000 characters including reference descriptions; the caller must check it.

## Prompts and audio

Use Reference map: and Image 1/Video 1/Audio 1 in the order of each array; explain each index in the prompt. This is a writing convention, not verified gateway parser syntax, and the script does not convert labels. Do not pass first/last frames as ordinary reference arrays.

Set audio explicitly when generated sound is required; omission does not imply automatic audio. Do not assume audio support without capability evidence. audio_setting only selects the editing audio track; it does not establish voice identity, lip sync or mixing support. Multi-shot wording does not guarantee exact cuts. Follow the [generation Skill](../../SKILL.md#command) for execution and recovery; never resubmit instead of querying.

## Request example

This example only checks compatibility with the current schema, routing and field forwarding; it does not prove gateway acceptance or that every parameter takes effect. Replace example.com placeholder media before execution.

```json
{
  "edits": [
    {
      "model": "happyhorse-1.0-video-edit",
      "filename": "horse-edit.mp4",
      "source_video": "https://example.com/source.mp4",
      "prompt": "Preserve the subject motion in the source video; replace only the background with snowy mountains.",
      "audio_setting": "origin",
      "reference_images": [
        {
          "url": "https://example.com/style.png",
          "role": "reference_image"
        }
      ]
    }
  ]
}
```
