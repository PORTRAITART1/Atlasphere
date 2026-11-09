# Project file and operations (schemaVersion 1 / 2)

Use the absolute deployed `scripts/project.py` path and an explicit absolute project path. Pass each operation as JSON on stdin using json.dumps; a request file is optional and belongs in a unique task temporary directory, not video root. See [file lifecycle](files-and-evidence.md). Do not interpolate user prompts into shell command text.

```sh
python /absolute/skill/scripts/project.py --project /absolute/workspace/video/project.json < operation.json
```

The command returns a success receipt with revision/projectPath or a failed result with exit code 1. `read` and `summary` return a compact project summary, **not the full project**. Use [query](queries.md) for selected entities and fields. Only explicit `--full` returns the entire document for backup/visualization/diagnosis; normally redirect it to a file instead of model context. All mutations except init require `expectedRevision`. After conflicts query the summary and affected IDs, then reapply the intended patch. File locking, validation and atomic replacement remain in force.

Do not use Editor.read/cat to read project.json or full receipts in normal operation. Normal access is summary → targeted query → semantic mutation → compact receipt. The internal Python `execute()` API intentionally still returns the full document for render.py and tests; it is not the Agent-facing query interface. CLI projection happens through `agent_response()`.

## 生成项目标准顺序（避免 revision 与悬空引用）

1. 新项目 `init` **不传 expectedRevision**，返回 revision=0；已有项目先 summary，不能重复 init。后续每次写操作使用上一条成功回执的 revision，读操作不增 revision，不手算固定值。
2. `set_creation` 保存 story/script/storyboards/shots，尚未建立的生成节点先用 `nodeIds: []`；分镜 imageNodeId 同样不能提前引用。
3. `put_nodes` 建立节点（同一请求可同时建立相互引用的合法节点）；再 `patch_creation` 关联 Shot 的 nodeIds，最后 `validate_plan`。
4. 准备实际请求 → `plan_round` → 每个单元 `start_run` → 调用一次 provider → 按真实结果 `record_run`。已有素材直接复用，不伪造新生成历史。
5. 有限检查并 `record_report`。只有通过且需要采用才 `adopt`，参数为 runId/outputId，**没有 nodeId**。unverified/fail 不 adopt，但成功生成的可播放候选可直接拼接。
6. `set_timeline` 的 clips 明确给出 id/shotId/nodeId/runId/outputId/inPoint/outPoint，按播放顺序排列；裁切基于实测时长，不填 filename 代替 ID。当前 timeline 要求成功 run/output，只有 supplied media 的节点不能直接拼接；已有生成素材复用原 run/output，不伪造生成历史。
7. `render.py --preview` → 复用素材证据做有限成片检查 → final 报告关联 exportIds → `deliver.py` → 最终回复并结束。

请求用 Python `json.dumps` 写入文件或传给 subprocess stdin，不把自然语言插进手写 shell JSON。参见可直接运行的离线顺序示例 [offline-sequence.py](../examples/offline-sequence.py)：用两份已有本地视频创建独立测试项目、自动跟进 revision 并验证规划，不调用模型、不伪造验收或生成记录。

### 常用载荷速查

以下是字段位置示例，ID、revision、实测范围和检查结论必须来自当前项目。无需为确认这些已记录的字段反复读取脚本源码；正常提交后按具体错误局部修正。

```json
{"operation":"summary"}
{"operation":"query","entity":"runs","id":"run-1","fields":["nodeId","status","outputs"]}
{"operation":"adopt","expectedRevision":9,"runId":"run-1","outputId":"output-1"}
```

`summary` 是 operation，不是 query entity。预览拼接无需 adopt；只有通过的输出需要供后续生成引用或明确选择时才采用。

CLI 响应的 `revision` 在顶层；查询条目在 `response["query"]["items"]`，不是顶层 items/project。串行调用先保存 init/summary 返回的 revision，再用每次成功回执更新；不要以 `None` 启动已有项目的写操作。使用 [offline-sequence.py](../examples/offline-sequence.py) 中的 subprocess + json.dumps 模式即可，不必另写通用操作链框架。

写好独立非空报告文件后再登记，`roundId` **在 report 内**；素材报告 `final:false`，交付汇总 `final:true` 并关联已存在的 exportIds。即使没有通过项，也保留全部必填数组/对象：

```json
{"operation":"record_report","expectedRevision":12,"reportId":"final-review-v1","report":{
  "roundId":"round-1","path":"reviews/final-review-v1.md","final":true,
  "results":[{"runId":"run-1","outputId":"output-1","verdict":"unverified"}],
  "checks":["填入真实检查工具、范围与证据路径"],
  "unverified":["填入未确认的内容和证据局限"],"findings":[],"paused":{},
  "exportIds":["film-v1"],"recommendations":[]
}}
```

### 已有视频纯剪辑：不创建生成轮次

`init` / summary → 复用本地素材并保存 timeline（音轨、字幕和静态片尾写入 timeline.composition）→ `render.py --preview` → 有限检查 → 写独立报告 → `record_report` → `deliver.py` → 收尾并结束。具体字段与导出命令见 film.md；不为这些已支持操作另写合成脚本或走 external-export。只有接入已经存在的外部成片时才使用 `register_external.py`，已确认上报的产物复用原交付。不要为报告伪造 round/run，也不要仅在 nodes.notes 留引用代替登记。

纯剪辑报告省略 `roundId`，`exportIds` 必须是非空数组且全部已登记；`results: []`、`paused: {}`。使用 checks/findings/unverified 记录成片检查与局限；`final:true` 表示报告收束，不代表全部内容通过，不会关闭生成轮次。已有生成轮次的报告仍使用上面的 roundId 契约。

```json
{"operation":"record_report","expectedRevision":1,"reportId":"edit-review-v1","report":{
  "path":"reviews/edit-review-v1.md","exportIds":["film-v1"],"final":true,
  "results":[],"paused":{},"checks":["填写实际技术检查和证据路径"],
  "unverified":["填写未确认内容；没有则留空数组"],"findings":[],"recommendations":[]
}}
```

revision 使用上一条实际回执；报告先落盘，再登记。程序保存文件哈希及所关联导出的不可变快照，续作使用新的 reportId、报告路径和 exportId，保留旧报告及依赖。通过 query reports 的 exportIds 或 summary 的 latestExportReport 查找；latestRoundReport 仍只表示生成轮次报告。

完整 timeline 载荷见 [film.md 的 Timeline 示例](film.md#timeline)；本页的标准顺序与该示例即可完成日常操作，不需要先通读内部校验实现。

## Shape

- `schemaVersion`: 2 for new projects, 1 remains readable without migration; `revision`: integer incremented on each successful mutation.
- `title`: project title; `nodes`: object keyed by stable IDs; `runs`: object keyed by unique submission IDs.
- Node: `kind` (text/image/video/audio), `title`, `prompt`, `parameters`, `references`, optional `notes` and supplied `media`. `put_nodes` patches supplied fields only.
- Reference: `{ "nodeId": "character-1", "role": "reference_image" }`. Role describes intended usage; provider-specific conversion remains the Agent's responsibility. Text references are copied as text. Media references require supplied media or an explicitly adopted output.
- Media: `{ "id": "asset-1", "kind": "image", "url": "https://..." }`; a returned local `path` is also supported. Prefer absolute paths; the film exporter resolves relative paths against the directory containing project.json. Optional metadata (duration, timestamp, dimensions, source) can be retained. Do not persist secrets.

For a user-supplied local image, use `media: {"id":"cup-reference","kind":"image","path":"/workspace/uploads/cup.png"}` on an image node. Do not put a local filename into the project's `media.url` (that field is HTTP(S)-only), and do not create a storage bucket merely to register it. Provider payloads have their own schema: the current video-generation `reference_images[].url` accepts an absolute local path and converts it to a data URI. Keep the project record's `path` distinct from that provider field; follow the selected provider's documented input support.
- Run: `nodeId`, `status`, immutable `snapshot` (creative node, resolved references, execution Skill and actual request), optional `taskId`, `outputs`, `observations`, `error`.
- Optional `story`, `script`, ordered `storyboards` and `shots`, `timeline` and immutable `exports`: see [film workflow](film.md). Old node-only projects remain valid.
- Adoption: node `adoptedRunId` and `adoptedOutputId`, set only through `adopt`. References resolve to that exact output, not the newest candidate. Display layout and redundant edge arrays are omitted.

## Standalone clip exploration (not the complete-story workflow)

For a complete story first follow [film workflow](film.md), save `set_creation`, assign generation nodes and run `validate_plan`. The example below only demonstrates low-level node/run operations for standalone exploration; node names are not Shot identities.

Initialize (fails if the project already exists):

```json
{"operation":"init","title":"Two scenes with one character"}
```

Add the supplied reference and two generation nodes together:

```json
{"operation":"put_nodes","expectedRevision":0,"nodes":{
  "character":{"kind":"image","title":"Main character","media":{"id":"character-source","kind":"image","url":"https://example.com/character.png"}},
  "shot-1":{"kind":"video","title":"Arrival","prompt":"The character arrives at the station.","references":[{"nodeId":"character","role":"reference_image"}]},
  "shot-2":{"kind":"video","title":"Departure","prompt":"The same character boards the train.","references":[{"nodeId":"character","role":"reference_image"}]}
}}
```

The URLs below are placeholders. Read the installed video Skill and prepare actual supported inputs. Record the exact request before executing it:

```json
{"operation":"start_run","expectedRevision":1,"nodeId":"shot-1","runId":"shot-1-v1","skill":"video-generation","request":{"videos":[{"filename":"shot-1-v1.mp4","prompt":"Reference map:\nImage 1 = main character\n\nScene: Image 1 arrives at the station.","reference_images":[{"url":"https://example.com/character.png","role":"reference_image"}]}]}}
```

`start_run` does not submit anything. It rejects unresolved media dependencies, duplicate run IDs and cyclic references. Version 2 story-video submissions also require completed script/storyboard/Shot planning; see `validate_plan` in the film workflow. It records `planned`; call the provider with the saved request next.

Record a provider event/result when actually observed. `evidence` is the relevant event/result object (not invented confirmation); the helper checks structure, not the authenticity of provider responses:

```json
{"operation":"record_run","expectedRevision":2,"runId":"shot-1-v1","status":"running","taskId":"actual-task-id","evidence":{"task_id":"actual-task-id","status":"queued"}}
```

After actual success:

```json
{"operation":"record_run","expectedRevision":3,"runId":"shot-1-v1","status":"success","outputs":[{"id":"shot-1-v1-output","kind":"video","url":"https://example.com/generated.mp4"}],"evidence":{"status":"success","url":"https://example.com/generated.mp4"}}
```

Adopt deliberately:

```json
{"operation":"adopt","expectedRevision":4,"runId":"shot-1-v1","outputId":"shot-1-v1-output"}
```

Continue shot-2 using the latest revision. To revise shot-1, patch its prompt and start a new run ID; the old snapshot and adopted result remain unchanged until another adoption.

## Failure and resume

Query summary/validate with `{"operation":"read"}` or `{"operation":"validate"}`. These do not mutate the file.

Map queued/running provider tasks to `running`; map only confirmed generation failure to `failed`. For temporary query errors, interrupted execution, expired local waits or uncertain submission outcomes, record `unknown` and preserve task ID plus error evidence. Resume the original task through the provider's documented mechanism; a later observed result can move `unknown` back to running or success. A confirmed failed run is terminal; a new generation uses a new run ID. The file does not automatically restart tasks.

Provider-internal retries belong to the same Agent invocation/run. Preserve all observed task IDs, retry order and final task/result in record_run evidence (appended to observations), without starting another run or consuming an extra Agent allowance. Once taskId is recorded, keep it unchanged; omit taskId from later record_run calls when the provider's retry ID differs, and put that ID in evidence instead. Recover/query the actual task identified by this evidence, not blindly the first taskId. Do not mark the run failed merely because an intermediate provider attempt failed while internal retries remain active. Only a separate Agent generation request needs a new run and a recorded allowance within the request’s production-round budget (see execution.md). If no ID is returned, retain the result evidence; never manufacture one.

## 本轮计划和报告

新增可选 `rounds`、`reports`，复用现有生成节点、run、采用和导出；操作为 `plan_round`、`record_report`。新生产流程必须先登记 round；旧文件缺少这些字段仍可恢复，不自动补历史。详见 [执行与验收](execution.md)。低层 node/run 示例用于解释旧兼容接口，不代表可以绕过新生产流程。

Round 快照只记录计划登记时的历史；提交时按当前数据校验结构、模式、范围和额度，不要求与历史快照全等。尚无 run 的单元可在原 round 内补齐参数；已登记 run 的请求快照不可修改。实际 request 由调用方准备并原样用于 provider，详见 [执行与验收](execution.md)。
