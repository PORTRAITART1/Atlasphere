# wan2.6 usage

Full model IDs: `wan2.6-t2v`, `wan2.6-i2v`.

## Routing and support boundaries

`wan2.6-t2v` is text generation and `wan2.6-i2v` is first-frame generation. Neither is in the current tool allowlist, so do not submit requests; this page documents selection limits only. Durations are restricted to 5/10/15 seconds; do not apply the 2.7 integer range. First/last frames, multimodal references, editing, extension, and audio capabilities remain unconfirmed. Account availability and parameter behavior have not been tested live.

## Parameters and reference media

These are static capability limits, not live account capabilities or a guarantee that every parameter has been tested. The tool does not enforce every model-specific constraint; check media against this page before submission. Tool defaults are `size=1280x720` and `seconds=4`; omitted `audio`/`resolution`/`ratio` fields are not sent. Table ranges are not automatically filled values, and usage names are not a `mode` parameter. Integer ranges are inclusive, `maxBytes` is in bytes, `totalSeconds` is the total for that role, and `refGroups` aggregates across roles. An unspecified limit does not mean unlimited.

Applies to: `wan2.6-t2v`.

| Usage (not a request field) | Parameters | Media roles (counts and limits) | Additional constraints |
|---|---|---|---|
| text | `{"audio":{"type":"boolean"},"negative_prompt":{"maxLength":500,"type":"text"},"ratio":{"options":["16:9","9:16","1:1","4:3","3:4"],"type":"enum"},"resolution":{"options":["720p","1080p"],"type":"enum"},"seconds":{"options":[5,10,15],"type":"enum"}}` | Not specified | Not specified |

Applies to: `wan2.6-i2v`.

| Usage (not a request field) | Parameters | Media roles (counts and limits) | Additional constraints |
|---|---|---|---|
| first_frame | `{"audio":{"type":"boolean"},"negative_prompt":{"maxLength":500,"type":"text"},"resolution":{"options":["720p","1080p"],"type":"enum"},"seconds":{"options":[5,10,15],"type":"enum"}}` | `{"first_frame":{"kind":"image","max":1,"min":1}}` | Not specified |

Conservative prompt limit: 32000 characters, including reference descriptions; callers must enforce this limit.

## Prompts and audio

Use `Reference map:` and `Image 1`/`Video 1`/`Audio 1` in each array's order, and state each numbered reference's purpose in the prompt. This is a prompt-writing convention: the script does not translate labels, and gateway parser support has not been verified. Do not represent first/last frames as ordinary reference arrays.

Set `audio` explicitly when generated audio is needed; omission does not imply automatic enablement. Do not assume audio support for modes without documented evidence. `audio_setting` is only an editing soundtrack option, not evidence of voice, lip-sync, or mixing capabilities. Multi-shot descriptions do not guarantee exact cuts. Follow the [generation Skill](../../SKILL.md#command) for execution and recovery; query existing tasks instead of resubmitting.

## Request examples

The repository allowlist does not permit these models, so there is no executable example. Do not silently switch models or modify the allowlist.
