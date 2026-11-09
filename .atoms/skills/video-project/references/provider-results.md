# Provider result recording

The project records observations; it neither selects gateways nor submits provider requests. Keep the selected Skill and exact script input in `start_run.skill` and `start_run.request`. Unified generation uses `video-generation` with `videos`; unified editing uses `video-editing` with `edits`; native Seedance uses `video-generation` with the official request object and `scripts/seedance/generate.py` (including native edits). Do not translate or replay a task on another interface.

For native Seedance:

- After `submitted`, record `running` with the returned `task_id` as `taskId` and the event as evidence. Preserve `record_path` for recovery.
- On `status: success`, record `success` with the same task ID. Create an output with a stable `id`, `kind: video`, and the returned `path` (the prepared browser-playable local file). A public URL is not required. Preserve the result as evidence, including playback conversion notices. Do not substitute the original provider URL or last-frame image for the video.
- A recoverable error, interrupted submission or uncertain polling/delivery result is `unknown`, with no successful outputs. Even when `task_status` says generation succeeded, a playback preparation failure is not a usable result. Recover by the same task ID through the native Skill; after recovery, update the existing run rather than starting another generation.
- Only a confirmed terminal provider failure is `failed`. If no task ID was returned, preserve available evidence and report uncertainty; do not invent an ID or resubmit blindly.
- Successful provider completion is not project acceptance: assess the candidate and pass the existing report/adoption gates before it feeds composition. The native generator already reports its output-file artifact. Do not report that same source clip again; a newly composed project export has its own delivery identity.

Unified results retain their existing per-item status, task identity and URL/local-path contract. Preserve the actual result as evidence and apply the same unknown-versus-terminal-failure and acceptance rules. Never map an outer batch completion event to success for every item.

Historical runs labelled `seedance-video-generation` retain that label and their original request/task IDs; it identifies the same native transport before the tool relocation. Resume using `video-generation/scripts/seedance/generate.py --task-id`, against the same endpoint/account. Do not rewrite history or submit a new task to migrate it.
