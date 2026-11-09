# 单次视频任务的收尾与修正

适用于直接调用生成/编辑工具、没有项目计划的单次任务。本参考负责执行与交付，不要求创建 project.json 或进入完整故事流程；创作尚未明确时先按 [创作指导](creation.md) 补齐，已有完整 Prompt 则直接适配执行。已有项目按其执行轮次继续，不以本流程重置额度。

## Correction authorization

- Follow the task's existing correction scope, remaining budget and stop conditions. A video-project task retains its production-round policy across clips, calls and resumptions.
- Without correction authorization, a standalone request gets one generation attempt, inspection and available-result delivery. No project-file lookup is needed to establish this default; ask before further generation.
- Correct only observed, actionable defects within that authorization; uncertainty alone does not justify another attempt. Provider-internal retries are separate; retain and disclose their actual evidence.
- Check unknown submissions through the original task instead of resubmitting. Explicit access/quota/channel/policy denials obey provider stop rules; do not bypass them.

## Acceptance and completion

Before the first `finish_task`, check the final candidate's decoding and video duration, inspect content against the request (and source/result correspondence for edits), and verify original audio when required using available tools. Repair confirmed, feasible defects within the active authorization and recheck affected items. Static samples do not prove continuous motion or audiovisual sync; record unavailable or inconclusive checks as unverified, not failed, and do not inspect indefinitely.

Accept video-duration differences within ±2.5% (inclusive), unless the original user or a later human instruction explicitly requires exact timing. A team member's paraphrase is not a new timing requirement. Tolerated duration/frame-count differences alone do not justify regeneration, padding or retiming; assess missing content and sync defects separately. Provider input limits and local export consistency checks remain unchanged.

Record the result and put one concise verdict in existing shared context and `RoleZero.finish_task.reply_message`: repairs/recheck (or none), target → measured video duration, absolute/relative deviation and tolerance PASS/FAIL, observed defects separately from unverified checks, rounds/attempts used and the stop/correct decision. A local report alone is not a completion reply. If the task owner challenges a tolerated deviation or unverified check, explain the measured verdict against the original request rather than tightening acceptance or regenerating without evidence. Deliver available results with their actual limitations.

## Sound requirements

Unless the user explicitly requests silence, video should include sound matching its scene and actions. No narration, dialogue or background music does not mean no environmental/action sound. For a selected model/mode with native audio support, explicitly send `audio: true` and specify the wanted sound in the prompt; native Seedance uses its own `generate_audio` field. Do not force unsupported fields on other models. Preserve explicit silence with the supported disabling parameter, and preserve intended source audio during edits. If sound is unavailable, report the gap or use an already authorized supported composition path rather than treating silence as accepted. Do not start extra paid audio generation without authorization.

Before acceptance, inspect actual audio: a container's audio stream may contain only silence. Decode/check signal and assess correspondence with the scene using available listening/video tools. Signal presence alone does not prove relevance, synchronization or adequate volume. Record unavailable listening checks as unverified; unexpected silence is a defect, not evidence that “no narration/music” was respected.
