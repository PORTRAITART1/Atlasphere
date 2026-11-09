# 剧本、分镜、Shot 与成片

操作使用 `project.py --project /absolute/workspace/video/project.json`，stdin JSON，以及最新 `expectedRevision`。先查 summary，再 query 所需实体。局部修改用 patch_creation 或 patch_timeline_clips；只有确需整体替换时才分页读取相关数组并调用 setter，保留无关记录。

## 普通视频的配乐、字幕和静态片尾（FFmpeg）

上传/已有视频无需生成记录：用 `put_nodes` 保存 `{"source":{"kind":"video","media":{"id":"source-v1","kind":"video","path":"../uploads/source.mp4"}}}`（作为 nodes 字段），Shot 的 nodeIds 引用 source；时间线 clip 使用 `{"id":"cut-1","shotId":"shot-1","nodeId":"source","mediaId":"source-v1","inPoint":0,"outPoint":5,"muted":false}`。mediaId 必须精确匹配该节点的 media.id，不能同时传 runId/outputId。生成结果仍使用原 runId/outputId，两种来源可混剪。不要为上传素材伪造 start_run/record_run，不修改安装的 Skill 脚本。先探测真实素材时长，再按 init → put_nodes → set_story/set_shots → set_timeline → render 的顺序执行，每次写入使用最新 revision。导出快照保留实际素材路径、媒体 ID 和文件哈希；后续修改文案保留素材及历史导出。

普通 Video 请求始终使用本项目，不因“宣传片”、配乐、字幕或可编辑片尾进入 Promo，不创建 `app/promo`。仅平台确认的 Overview 项目宣传入口使用 Promo/Remotion。复杂组件动效不在本渲染器能力范围，不得静默更换创作流程。

`set_timeline` 的完整 timeline 可增加 `composition`，以下示例假设原片段共 8 秒，片尾追加 2 秒，总长 10 秒：

```json
{
  "composition": {
    "fontPath": "/absolute/path/to/installed/CJK-font.ttc",
    "music": {"path": "../assets/music.wav", "volume": 0.2, "inPoint": 0, "loop": false},
    "captions": [{"start": 0, "end": 3, "text": "雨后，听见自然"}],
    "endCard": {"duration": 2, "text": "慢下来\n看见身边的美"}
  }
}
```

这是 timeline 的可选字段示例，不是单独的 `set_timeline` 请求；保留现有 fps、resolution、aspect、clips。字幕时间基于最终视频，从 0 开始，end 不包含边界帧；片尾时长向下量化到整帧并计入 story.targetDuration。字幕、片尾均可省略；纯配乐不需要 fontPath。`music` 支持一条独立音轨，与未静音片段原声混合，短音轨默认补静音，只有明确指定 loop=true 才循环。音量为线性增益，注意避免混音过响。

字体必须是运行环境已有、支持所用文字的字体（可用 `fc-list :lang=zh file` 查找）；不要照抄示例路径或自动安装字体。中文应选中文字体。缺少合适字体时明确说明，不生成方框文字冒充通过。字幕自动换行，白字描边；片尾为深色背景居中文字，不承诺复杂动画或前端可视化编辑。

顺序：保留本地素材/配乐 → 更新 story 总时长 → 用当前 revision 保存完整 timeline → 用原 `render.py` 命令和新 export ID 渲染 → 一次有限内容检查 → 原交付入口。后续只改文案时修改 timeline.composition 并渲染新 export，复用视频、音轨；历史快照、成片和回执不覆盖。无需新生成素材、创建脚本或建立 React 工程。

文本保存在 timeline 和导出快照中；音轨、字体路径与哈希记录在导出 sources 中，均属于依赖，不清理。字幕/片尾 PNG 仅在本次导出临时目录中生成，成功或失败退出后自动移除；无项目根目录散落文件。旧时间线无需迁移。外部 Remotion 成片登记仅用于已有产物兼容，不代表普通视频可以新建 Promo。

## 规划结构（schemaVersion 2）

新项目 `init` 使用版本 2。先 `set_story` 保存 `synopsis` 和正数 `targetDuration`；再用 `set_creation` 原子保存/修改以下创作字段（只替换请求中提供的字段）：

```json
{
  "operation": "set_creation",
  "expectedRevision": 1,
  "creation": {
    "script": {
      "id": "script-branch",
      "version": "v1",
      "paragraphs": [
        {
          "id": "p-obstacle",
          "text": "红纸船随水漂流，船头撞上落枝，船身偏转卡住。"
        }
      ]
    },
    "storyboards": [
      {
        "id": "b-approach",
        "paragraphIds": [
          "p-obstacle"
        ],
        "freedom": "构图细节可调整，保留接触位置、屏幕方向与关键状态",
        "description": "红纸船与树枝；低侧机位，船在左，树枝在右前方；红船船头尚未接触树枝。"
      },
      {
        "id": "b-contact",
        "paragraphIds": [
          "p-obstacle"
        ],
        "freedom": "构图细节可调整，保留接触位置、屏幕方向与关键状态",
        "description": "红纸船与树枝；同机位，船头与枝接触点清楚；船头抵住树枝，船身尚未完全偏转。"
      },
      {
        "id": "b-stuck",
        "paragraphIds": [
          "p-obstacle"
        ],
        "freedom": "构图细节可调整，保留接触位置、屏幕方向与关键状态",
        "description": "红纸船与树枝；同机位，船身横在枝旁；船身偏转后卡住，旁边仍有水流。"
      }
    ],
    "shots": [
      {
        "id": "s-obstacle",
        "title": "落枝拦停",
        "storyboardIds": [
          "b-approach",
          "b-contact",
          "b-stuck"
        ],
        "duration": 5,
        "acceptance": [
          "接近、接触、偏转顺序成立",
          "船头与枝实际接触",
          "无硬切或位置跳变"
        ],
        "nodeIds": [],
        "description": "红纸船从自由漂流转为受阻：低机位侧面近景保持固定构图，水流从左向右推船前行；船头先触枝形成支点，船身再随水流偏转，最终卡住，水继续从旁流过。全程连续无切镜，水流声，无对白。"
      }
    ]
  }
}
```

以上 revision=1 假设刚 init（返回 revision=0）并执行过一次 set_story；实际始终使用上一条成功回执的 revision。nodeIds 先留空，put_nodes 成功后再关联，不能引用尚未创建的节点。

这是局部设计示例，不是旧案例的历史记录。完整可校验文件见 [branch-stop.json](../examples/branch-stop.json)。

- `script.paragraphs` 顺序是剧本顺序，`storyboards` 顺序是设计记录顺序，`shots` 顺序是选定镜头顺序；镜内先后以 `shot.storyboardIds` 为准，允许导演重排揭示顺序。
- 每项都有稳定 ID，ID 与数组位置无关。`storyboard.paragraphIds` 可以关联多个段落，同一段落也可关联多个分镜。选定分镜只属于一个 Shot；不同拍法使用独立分镜 ID，可用额外 `planId` 分组。未选备选可以保留在 storyboards 中，不计入选定覆盖。
- 新分镜用非空 `description` 描述一个关键瞬间，按需考虑主体、构图和状态，不逐项填独立字段；可保留 `requiredState`、`freedom`、`notes`。可选 `imageNodeId` 必须指向 image 节点，无需逐分镜生图。
- Shot 的 `storyboardIds` 允许规划时为空；生成前不可为空，且须有非空 `description` 与非空 `acceptance`。description 用连贯文字描述分镜之间的连续动作、因果、必要摄影、起止状态与声音，不逐项填独立字段。跨段落关系通过其分镜追溯，不另存可能漂移的反向 Shot ID。
- 在 `put_nodes` 建立实际生成单元后，用 `set_shots` 或 `set_creation` 更新 `nodeIds`。它是多对多关系：多个执行单元可服务同一 Shot，一个单元可服务多 Shot；与分镜数量无关。共享图片节点放 `references`，不放 `shots.nodeIds`。重试用新 run，不另建 Shot。
- `set_creation` 可同时修改 story/script/storyboards/shots，便于调整关联而不产生中间悬空引用；旧创作状态自动存入 `creationHistory`（含 sourceRevision）。版本 2 的 set_story/set_shots 也保留创作历史。修改不会重写任何 run、采用、timeline 或 export。

提交视频前运行 `{"operation":"validate_plan"}`，该只读操作检查完整选定剧本覆盖、分镜关联、所有 Shot 组织及生成节点分配。版本 2 一旦有创作字段，`start_run` 对视频强制相同检查，并要求当前生成节点属于 Shot；不会阻止前期图片/音频资产生成。自由单视频项目无创作字段时无需剧本。结构检查不代表创意、模型能力或视觉验收通过。

新 run 保存 script、storyboards、story 及相关 shots 快照；新导出保存完整创作链路。只读展示可由 paragraph → storyboard → Shot → node → runs/adoption → timeline clips → exports 追溯，不依赖 block。

## 旧项目兼容

不变更 schemaVersion。分镜没有 `description` 时继续接受完整的 `subject/composition/state`；Shot 没有 `description` 时，生成前继续接受完整的 `intent/action/camera/startState/endState/sound`。新旧实体可混用；同一实体两种格式并存时，以非空 description 为当前创作描述，旧字段仅保留兼容。显式提供空白或非字符串 description 会报错，不回退到旧字段。读取、查询、校验不会拼造 description、迁移记录或改写历史。已有独立字段仍可按原接口查询和更新；使用 description 的实体应更新 description，不靠修改旧字段改变其当前描述。Shot 草稿可以暂缺描述，但生成前必须补齐。

生成节点继续使用 `prompt`，它为当前生成单元编写实际模型请求，不要求与分镜或 Shot 的 description 逐字重复。已登记 run 的实际请求快照不随当前创作描述变化。

版本 1 无需迁移即可读取、修改节点、续查、采用、拼接导出；不自动添加 script/storyboards，不重写历史。`set_creation` 显式升级为版本 2 并保存旧创作快照；升级可以分步进行，但完成规划前不能新增故事视频 run。它不会补造分镜或将新设计灌进历史 run/export。只想恢复旧任务时使用原 record_run，不需升级。

## Timeline

After successful generation, use `set_timeline`. Explicit run/output IDs pin each source; later adoption of another candidate never silently changes a cut. Array order is playback order. Each clip must point to a shot and one of that shot's generation nodes.

```json
{"operation":"set_timeline","expectedRevision":12,"timeline":{
  "fps":24,"resolution":720,"aspect":"16:9","clips":[
    {"id":"cut-1","shotId":"shot-1","nodeId":"boat-launch","runId":"launch-v1","outputId":"launch-output","inPoint":0,"outPoint":5,"muted":false,"transitionFrames":0},
    {"id":"cut-2","shotId":"shot-2","nodeId":"boat-obstacle","runId":"obstacle-v1","outputId":"obstacle-output","inPoint":1,"outPoint":6,"muted":false,"transitionFrames":0}
  ]}}
```

Each trim contributes `floor((outPoint-inPoint)*fps + 1e-6)` frames. Incoming `transitionFrames` supports 0 (hard cut), 2, 4 or 6 frames of paired video/audio overlap; first clip must be 0. Missing values retain hard cuts. Strongly related separately rendered clips normally use explicit 2. Actual overlap is capped at half either adjacent clip’s frame count; total frames subtract all actual overlaps before adding the end card. FPS: 24/25/30/60; resolution: 720/1080; aspect: 16:9/9:16/1:1. Sources are scaled and letterboxed without distortion. `set_timeline` persists `muted: false` for newly supplied clips that omit it, retaining source audio; explicitly use `true` only for intended silence or planned sound replacement. Legacy stored timelines that omit `muted` retain their old silent interpretation on read/render; do not rewrite them or old exports. Sources without audio still produce silence and require an acceptance finding when sound is expected. Independent audio, subtitles and a static end card use the optional `timeline.composition` below in the SAME `render.py` workflow. The render path reuses video-editing’s shared FFmpeg assembly core. Independent J/L audio offsets and complex animated layouts are unsupported; do not create a separate renderer for supported composition features.

Explicitly muted output normally contains a silent AAC track; report "silent" rather than "no audio stream". This is correct only when silence was intended. For every delivered video, probe the audio streams and perform one bounded decoded signal/loudness check (for example `ffmpeg -hide_banner -nostdin -i <file> -map 0:a:0 -vn -af volumedetect -f null -`). No stream or a fully silent decoded track is a sound defect when the user did not request silence. A stream, successful decode or nonzero signal is not proof that sound matches the picture: listen with an available audio/video tool, or mark correspondence/synchronization as unverified. Do not rerender merely because ffprobe lists an audio stream, and do not claim an all-silent track satisfies "no narration/music".

## Render and inspect

Split generation defaults to a preview of playable candidates, including content-failed/unverified outputs of successful provider runs. Adoption is not required for timeline assembly; it remains required for generated downstream references. Whole-film generation delivers the original with its actual review status, without mandatory rendering.

Use `--preview` below. The receipt/export and compact response include `delivery.kind=preview`, `contentAcceptance=not_assessed_by_renderer`, target duration, actual duration delta, and `unrepresentedShotIds`. The latter compares timeline shotId links only: it does not prove missing story content or observed internal cuts, especially for multi-Shot units. Explain actual coverage, defects and omissions in the acceptance report and link its exportIds. Do not fabricate internal Shot ranges from budgets. An all-material preview can still fail content acceptance.

Missing/corrupt sources are errors, never silently skipped. Query/probe the relevant sources, explicitly save an available-only timeline, preserve previous exports, and render a new preview ID. Report partial duration and omitted story material; do not pad or regenerate. No playable sources means no render. Technical rendering does not modify reports, adoption, runs or dependent-generation gates.


```sh
python /absolute/skill/scripts/render.py --project /absolute/workspace/video/project.json --export-id film-v1 --preview
```

Run via background Terminal when needed and wait for completion. Requires installed `ffmpeg` and `ffprobe`; text composition also uses the existing Pillow dependency and an explicitly selected installed font. The exporter:

- Reads a consistent project snapshot, resolves existing local media first, otherwise fetches its recorded HTTP(S) CDN URL and retains the original under video/sources for offline reuse; partial downloads alone are temporary.
- Probes actual media; always rejects out-of-range cuts. Without `--preview`, also rejects timelines differing from story target duration by more than one frame. `--preview` allows actual-duration delivery without changing the story target. Never repeats/freezes/stretches footage silently to reach 30 seconds.
- Writes `video/exports/film-v1/film.mp4` and `receipt.json`; verifies frame count and duration. Trim/fps/concat boundary rounding permits up to two output frames per clip, capped by 0.5 seconds, 5% of scheduled frames, and strictly less than half the shortest clip. Duration allows this frame budget plus one frame for last-timestamp/sample-end convention and a bounded time-base/decimal epsilon. Frame-count versus duration consistency is checked separately; missing/corrupt sources, major truncation and abnormal duration still fail. Do not change fps to bypass validation.
- Success and failure receipts/CLI results expose `validation`: expected/actual frames, duration and fps, time base, clip frame counts, tolerances, signed deltas and errors. Output `frames`/`duration` are measured, not planned. Diagnose from that receipt first; do not rerender merely to obtain missing measurements.
- Records an immutable `exports.film-v1` with source revision, story, script/storyboards when present, shots, timeline, exact media and source/output checksums. It does not change adopted clip results.
- Refuses to overwrite an existing export folder. On error, the receipt explains failure; use a new ID for a corrected render. If the project changed during rendering or registration fails with a filesystem error, the complete receipt is preserved, status is `unrecorded`, exit code 1, and the output/receipt remain. Query the project summary and `receipt` metadata before attaching it using `record_export` with `receiptPath` and a fresh revision, or render the revised timeline with a new ID.

`record_export` accepts `exportId` and `receiptPath` (the script loads the complete actual receipt internally); the existing structured `record` input remains available to internal callers; do not invent successful export records. Historical export snapshots remain after later project edits.

For visual evidence use [contact_sheet.py](files-and-evidence.md), one overview per source and a separate export overview. It retains timestamps and source identity, cleans only its own scratch frames, and optionally retains a few full-size details for a targeted recheck. Do not write repeated extraction shell scripts or delete existing report evidence.

Follow the finite inspection budget in execution.md. Reuse source story/action evidence and inspect only joins and overall playback in the assembled film. Conflicting or inconclusive instant-action evidence stays unverified; do not increase frame sampling or rerender to seek certainty. Confirm measured duration and distinguish technical usability from content conformity; deliver a usable preview promptly. The export is local. Follow [local-file chat delivery](delivery.md) with `scripts/deliver.py` to report the existing MP4 as a video artifact, then let the normal final reply inject its card; no OSS upload is required. Preserve review labels and defects; delivery success is not content acceptance. If reporting fails, keep the local file and resume delivery without rendering again.

## 当前执行策略

在保留上述创作原则的基础上，执行遵循 [两条路径与最多三轮自主修正](execution.md)：不超过 30 秒且真实能力支持时优先整段；较长、精确切点或不适用时拆分。每轮按登记计划各单元一次；默认首次产出加最多两轮有依据的局部修正，达标提前交付。小样、补拍和局部修复均计入同一请求预算，不额外增加轮数。

## 已有 Remotion 或其他外部成片

已有 MP4 不需要通过 `render.py` 重渲染来登记。使用 `scripts/register_external.py` 核验并保存独立成片副本、来源/代码快照及回执，再复用项目总览与交付流程：

```sh
python /absolute/skill/scripts/register_external.py \
  --project /absolute/workspace/video/project.json \
  --export-id mori-v1 --producer remotion-cli \
  --video /absolute/workspace/app/promo/out/promo.mp4 \
  --source /absolute/workspace/assets/videos/shot-1.mp4 \
  --audio /absolute/workspace/assets/audio/bgm.mp3 \
  --code /absolute/workspace/app/promo/src/PromoVideo.tsx \
  --code /absolute/workspace/app/promo/src/timeline.ts
```

重复 `--source`、`--audio`、`--code` 列全本次实际依赖；合成入口、场景组件、时间线、配置、package.json与锁文件等必要代码应纳入。使用真实文件路径，不把逻辑filename当实际路径。脚本只检查已有视频的技术可用性，不证明内容符合度，不生成、渲染或上报媒体。渲染后记录的项目快照明确标注 `registeredAfterRender`，不能冒充渲染前快照或 `render.py` 时间线校验。

外部时间线接点未知时，总览 `joinCoverageKnown=false`，只做均匀抽样；不得由 `uncoveredJoinTimes=[]` 推断全部接点通过。成片总览失败或接点未知不扣住可播放预览。

若官方 Remotion 渲染工具的 `delivery_status=reported`，直接复用其视频卡片，登记后不再调用 `deliver.py`。保存工具返回的版本 ID、receipt 与真实 output_path；pending/unknown 按 [交付恢复](delivery.md#原生-remotion-交付恢复)恢复同一版本，不另走 deliver.py 重复上报。若仅用本地 CLI 渲染、尚未上报，再按 delivery.md 交付。登记入口不创建虚假的 delivery complete 记录。后续改广告语使用新 export ID，保留旧成片与回执；状态冲突只恢复登记，不重新渲染。
