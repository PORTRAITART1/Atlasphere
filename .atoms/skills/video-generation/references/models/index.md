# Video model index

This is a static capability catalog, not a live list of models available to the current account. Read the matching document when the user specifies a model; explain unsupported requests instead of silently switching. Otherwise omit `model` to use the runtime default for the current mode. If that default meets the request, do not compare every model; read candidate documents only as needed. Do not make paid probes or automatically add candidates.

G-T = text generation; G-R = reference generation; E = video-editing. An allowed tool route does not establish gateway account availability or parameter validation. The table uses built-in allowlists, which runtime configuration can override. Do not infer unknown modes from model names. See the selected model page for reference counts, audio, and first/last-frame limits. There is currently no unified dynamic capability query tool.

| Full model ID | Capabilities | Tool entry | Validation scope | Details |
|---|---|---|---|---|
| `wan3.0-video` | text, first_frame, frames, reference | G-T/G-R | Successful 5/10s image-reference and 5s video-reference runs; 24s unverified | [wan3.0](wan3.0.md) |
| `wan3.0-video-prime` | text, first_frame, frames, reference | G-T/G-R | Account availability and parameter behavior unverified | [wan3.0](wan3.0.md) |
| `seedance-2.5` | text, first_frame, frames, reference, edit | G-T/G-R/E; default model; see model page for editing adapter | Account availability and parameter behavior unverified | [seedance-2.5](seedance-2.5.md) |
| `msl-seedance-2.0-mini` | text, first_frame, frames, reference | Not allowlisted | Account availability and parameter behavior unverified | [seedance-2.0](seedance-2.0.md) |
| `msl-seedance-2.0` | text, first_frame, frames, reference | Not allowlisted | Account availability and parameter behavior unverified | [seedance-2.0](seedance-2.0.md) |
| `msl-seedance-2.0-fast` | text, first_frame, frames, reference | Not allowlisted | Account availability and parameter behavior unverified | [seedance-2.0](seedance-2.0.md) |
| `seedance-2.0-fast` | text, first_frame, frames, reference | G-T/G-R | Account availability and parameter behavior unverified | [seedance-2.0](seedance-2.0.md) |
| `seedance-2.0` | text, first_frame, frames, reference | G-T/G-R; editing route allowed, protocol unconfirmed | Account availability and parameter behavior unverified | [seedance-2.0](seedance-2.0.md) |
| `wan2.7-t2v` | text | G-T | Account availability and parameter behavior unverified | [wan2.7](wan2.7.md) |
| `wan2.7-i2v` | first_frame, frames | G-R | Account availability and parameter behavior unverified | [wan2.7](wan2.7.md) |
| `wan2.7-r2v` | reference | G-R | Account availability and parameter behavior unverified | [wan2.7](wan2.7.md) |
| `wan2.7-videoedit` | edit | E | Account availability and parameter behavior unverified | [wan2.7](wan2.7.md) |
| `wan2.6-t2v` | text | Not allowlisted | Account availability and parameter behavior unverified | [wan2.6](wan2.6.md) |
| `wan2.6-i2v` | first_frame | Not allowlisted | Account availability and parameter behavior unverified | [wan2.6](wan2.6.md) |
| `happyhorse-1.0-t2v` | text | Not allowlisted | Account availability and parameter behavior unverified | [happyhorse](happyhorse.md) |
| `happyhorse-1.0-i2v` | first_frame | Not allowlisted | Account availability and parameter behavior unverified | [happyhorse](happyhorse.md) |
| `happyhorse-1.0-r2v` | reference | Not allowlisted | Account availability and parameter behavior unverified | [happyhorse](happyhorse.md) |
| `happyhorse-1.0-video-edit` | edit | E | Account availability and parameter behavior unverified | [happyhorse](happyhorse.md) |
| `happyhorse-1.1-t2v` | text | G-T | Account availability and parameter behavior unverified | [happyhorse](happyhorse.md) |
| `happyhorse-1.1-i2v` | first_frame | Not allowlisted | Account availability and parameter behavior unverified | [happyhorse](happyhorse.md) |
| `happyhorse-1.1-r2v` | reference | G-R | Account availability and parameter behavior unverified | [happyhorse](happyhorse.md) |
| `veo-3.1-generate-001` | Unconfirmed | G-T/G-R | Parameters and live behavior unverified | [Pending details](pending.md) |
| `vidu-ad-one-click` | Unconfirmed | Dedicated ad entry, not generation/editing | Unverified | [Pending details](pending.md) |
