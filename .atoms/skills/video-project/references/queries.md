# Agent 数据访问接口

完整 JSON 是持久化存储，不是默认上下文。所有以下 stdin 操作通过本 Skill 的绝对 `scripts/project.py --project /absolute/workspace/video/project.json` 路径执行。不要通过 Editor.read/cat 读取完整 project.json/receipt；损坏文件、脚本无法加载或明确诊断除外。创作方法按 [创作指导](creation.md) 的任务条件读取。

## 1. 摘要优先

```json
{"operation":"summary"}
```

省略 operation 或使用 read，CLI 都返回摘要。顶层包含 revision。summary.recorded 给 schema、实体数量及各 run 状态数量；derived 给推导阶段、按存储插入顺序选出的最新 export/round ID 和需关注的未解决/失败运行数量。推导阶段不是验收结论。项目目前没有显式“当前成片”指针，`explicitCurrentExportId:null` 不表示没有成片；用最新记录 ID 查询 export，再结合报告判断。旧项目没有的记录不补造。

摘要也给最新轮次最近报告的 ID、final 字段及暂停/失败/未验证数量；这不是所有历史报告的综合验收。需要进一步判断暂停/验收时 query reports/rounds；失败/未解决运行用 runs 状态过滤。摘要不是把所有历史失败认定为当前交付失败。

## 2. 实体、ID 与投影

```json
{"operation":"query","entity":"clips","fields":["muted"],"limit":10}
```

始终返回实体 id（不必放入 fields）。默认投影保留主要关联，省略原始请求、observations、完整快照、历史与媒体大字段。结果带 selectedFields/projectionNote、unselectedFields/unselectedFieldCount、超限 omittedFields（字段名和字节数）；不会静默裁断 JSON。默认 run outputs 仅投影 id/kind；查询实际媒体位置可显式选择 `outputs.0.path`、`outputs.0.url`，或分页下钻 outputs。

支持 entity：paragraphs、storyboards、shots、nodes、runs、adoptions、clips、timeline、exports、rounds、reports、history、story、script、receipt。

- 普通实体用稳定 id；adoptions 用 nodeId 作为 id。history 用记录的 sourceRevision 字符串作为 id；timeline/story 的单对象查询 id 为同名字符串，script 使用自身稳定 id。
- paragraphs 返回 scriptId；分镜关联 paragraphIds，Shot 关联 storyboardIds/nodeIds，run 关联 nodeId/roundId，clip 关联 shotId/nodeId/runId/outputId，export 查询 sourceRevision 与成片位置。需要的关联字段可在 fields 中指定。
- receipt 额外传 `receiptPath`，id 为 receipt；路径相对 project.json 所在目录解析，仅脚本内部加载。

```json
{"operation":"query","entity":"shots","id":"s-obstacle","fields":["description","storyboardIds","nodeIds"]}
{"operation":"query","entity":"runs","where":{"nodeId":"unit-obstacle","status":"success"},"fields":["status","outputs.0.id","outputs.0.path"],"limit":5}
{"operation":"query","entity":"exports","id":"film-v1","fields":["output.path","output.duration","snapshot.sourceRevision"]}
{"operation":"query","entity":"receipt","receiptPath":"exports/film-v1/receipt.json"}
```

分镜与 Shot 默认投影包含已保存的 `description`，旧分镜字段及 Shot 的 intent 仍按原默认投影返回；其他旧字段可用 fields 定向获取。查询不拼接或推导 description，未保存的字段不会补造；两种格式并存时按 [兼容规则](film.md#旧项目兼容) 解读。description 也遵守下文的输出上限与文本分段规则。

where 是字段精确匹配的 AND 条件，不是任意代码或模糊搜索。fields 支持点分隔字段和数组索引，只读；不是 JSON 路径写接口。缺失实体得到 total:0，投影中不存在的字段不输出。

## 3. 分页与较大字段

默认每页 10 条，上限 50。页面投影约束在 12,000 UTF-8 JSON 字节内（另加短回执包头）；页因字节上限提前结束也返回 nextCursor。游标绑定 revision 和原查询，继续时保留原查询参数，仅增加 cursor。期间项目变化或参数改变会明确报错，需重新查询，不能拼接混合版本的页面。

单个字段超过 3,000 序列化字节时不直接展开，返回 omittedFields 与下钻指引；即使显式 fields 请求也不会无限展开。显式 `field` 下钻一个字段：

```json
{"operation":"query","entity":"runs","id":"run-1","field":"snapshot.request","limit":5}
{"operation":"query","entity":"runs","id":"run-1","field":"snapshot.request.videos.0.prompt","textOffset":0,"textLimit":1000}
```

对象按键、数组按索引分页，较大的子值继续提供 dotted field 路径；长文本返回 totalChars/nextTextOffset，每次至多 2,000 字符。长文本分段过程中应核对顶层 revision，变化则重新开始。完整数据仍留在文件中。若一个投影项仍超过页预算，明确拒绝并要求减少 fields，而不是静默截断。

## 4. 局部业务修改

```json
{"operation":"patch_timeline_clips","expectedRevision":42,"updates":{"cut-1":{"muted":false},"cut-2":{"muted":false}}}
{"operation":"patch_creation","expectedRevision":43,"entity":"shots","updates":{"s-obstacle":{"description":"固定低机位近景，水流推船接近树枝，船头接触后偏转卡住；水流声，无对白。"}}}
```

patch_timeline_clips 仅支持已有 clip 的 muted、inPoint、outPoint、transitionFrames 及 shot/node/run/output 关联；保留数组顺序和未改字段，统一校验后一次原子写入。改动会改变当前 timeline，不重写既有 exports，也不重新渲染成片。transitionFrames 指当前片段入点，支持0/2/4/6，第一片必须0；短片实际重叠自动限幅，查询默认返回该字段。恢复声音仅设置 muted:false；源视频没有音轨时仍无声音，实际检查按验收原则进行。

patch_creation 支持已有 paragraphs、storyboards、shots 的明确字段白名单，不修改 id/顺序；沿用 set_creation 的历史快照保护。节点局部修改沿用 put_nodes。结构性批量重排仍使用现有业务 setter。没有通用任意 JSON 路径写入口。

写回执仅含成功状态、revision、operation 和受影响 ID（最多列 50 个，更多明确计数），以及相关 run/export/round/report ID。旧 setter 全量替换前仍须查询相关 section，不得用省略后的投影当完整数据覆盖。

## 5. 导出、备份和内部消费者

恢复未登记导出无需读完整 receipt：

```json
{"operation":"record_export","expectedRevision":44,"exportId":"film-v2","receiptPath":"exports/film-v2/receipt.json"}
```

先 query 其 metadata/sourceRevision，确认是否适合附加到当前项目；不要伪造导出。

显式备份：用 read 加 `--full`，将 stdout 重定向到备份文件。该输出保留已有响应格式 `{status,revision,projectPath,project}`；适合备份/可视化/诊断，不作为 Agent 正常读接口。没有默认全量输出。

Python 内部 `execute()` 继续返回完整 dict，render.py 不经过 CLI 投影，保证拼接使用完整历史与媒体。限制的是工具返回给模型的数据量，不是脚本内存加载。Skill 不能强制禁止通用 Editor/Terminal 直接访问文件；这是流程约束，不是底层访问隔离。

实测小猫临时副本流程及字节数见 [恢复七个 clip 声音](../examples/query-unmute-offline.md)。
