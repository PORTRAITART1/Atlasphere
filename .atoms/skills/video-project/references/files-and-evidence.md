# 文件生命周期与关键帧总览

先按真实引用与任务状态判断保留范围，不按 `.json`、`.sh` 等扩展名批量删除。本 Skill 不提供删除既有项目的自动清理器，也不迁移旧路径。

## 必须保留的依赖

- `project.json` 是续作入口；其中 run 快照保存实际 request，不能为清理请求文件而改写历史。
- 被 nodes、runs、timeline、exports、reports 或尚未完成任务引用的原视频、参考图和音频必须本地保留。生成工具返回的本地归档应优先复用，不只依赖可能过期的 URL。`render.py` 和 `contact_sheet.py` 在本地源不存在时，将下载的原视频保留在 `video/sources/<不含URL的身份哈希>.mp4`，可离线续作；这是兼容补充，不搬迁已有 assets。其他参考图/音频继续使用现有生成工具的本地归档，缺失时先下载到当前 workspace 的 assets，再记录真实路径。
- 当前成片、仍被项目/报告引用的历史成片及用户要求保留的版本；对应 `exports/<id>/receipt.json` 保存快照、来源本地路径、哈希与渲染校验，不能只留 MP4。
- `deliveries/<id>.json` 保存上报阶段、UUID、哈希，用于恢复和避免重复上报。不能因上报成功就删除。
- 已登记报告的路径、内容和 SHA-256 已固定。报告及正文/结构化字段引用的证据不能删除、覆盖或移动；续作使用新报告和新证据 ID。
- pending/running/unknown 任务、交付恢复和未解决故障还需要的请求、日志与诊断文件，保留到明确解决。
- `project.json.lock`、交付 `.lock` 由程序管理，普通任务收尾不删除。锁文件存在不代表锁仍被持有，删除可能破坏并发互斥。

## 临时文件规则

简单操作直接用 Terminal 执行；操作 JSON 用 `json.dumps` 通过 stdin 传递，无需每步另建脚本或 request 文件。必须落盘时，用当前项目下 `tempfile.mkdtemp(prefix="task-", dir=<video>/.tmp)` 创建唯一任务目录，将本轮请求、一次性脚本与临时日志集中放入其中；在记录任务 ID/后台 tab 时同时记录其目录。不要在 video 根目录生成 `src-frames2.sh`、`diag-fps.sh` 等文件，也不要硬编码开发机路径。

需要临时任务台账时，也放在本轮任务目录内（如 `task.json`），记录自己创建的精确路径、关联任务/后台 tab 和已知状态；不要另建 `video/current-task.txt`。台账不替代 project、导出/交付回执或已登记报告。沿用已有记录路径，不为整洁移动或改写历史记录。

短命且同步完成的工作用 `TemporaryDirectory`。后台任务不能放在父命令退出就自动清理的临时上下文中；用持久任务目录，等进程确实结束且状态已记录后再决定清理。运行未知、仍有后台进程使用、用于恢复或仍在调查的目录继续保留。

Agent 收尾只处理**自己本轮创建、执行已结束、无引用、无后续依赖**的精确路径。操作请求只有在成功回执确认且必要内容进入 project 状态后才可清理；报告若链接到请求或脚本，则该文件已是证据，必须保留。禁止对 video 根目录、reviews、assets、exports、deliveries 或锁文件做通配删除。清理失败不能阻止成片交付，记录具体残留路径和“确认任务结束/引用解除后再处理”的条件。

旧项目清理是单独任务：先给 dry-run 清单（精确路径、创建者、关联任务状态、引用检查、建议保留/删除及理由）供审阅；未确认归属或引用时一律保留。报告里的 Markdown 链接也是引用，不能只搜索 JSON。当前实现不自动执行这种清理。

## 总览图入口

复用 FFmpeg/ffprobe 与已有 Pillow；不安装新系统工具，不调用模型。输入必须来自 project 里的真实 run/output 或已登记 export，保留原视频。每份来源/版本使用独立命名空间和新的 evidence ID，不覆盖旧证据。

```sh
python /absolute/skill/scripts/contact_sheet.py \
  --project /absolute/workspace/video/project.json \
  --run-id actual-run --output-id actual-output --evidence-id overview-v1

python /absolute/skill/scripts/contact_sheet.py \
  --project /absolute/workspace/video/project.json \
  --export-id preview-v1 --evidence-id overview-v1
```

生成/编辑结果也必须走上述入口：先以真实成功结果 `record_run`，再使用返回记录中的 run-id/output-id 抽帧；不能先自行抽帧再补登记。源片和结果均禁止用临时 FFmpeg/Pillow 脚本替代本工具或手写标签，`-ss` 请求时间不等于实际解码PTS。技术探测、完整解码与音轨修复仍可用FFmpeg。登记/抽帧失败时记录未验证及局限，不临时重写采样器；保留可播放交付。仅音轨变化且视频码流未变时直接复用已有合规视觉证据。

返回真实 `sheet` 和 `metadata` 路径。默认保留：

```text
video/reviews/source-<身份哈希>/overview-v1/contact-sheet.jpg
video/reviews/source-<身份哈希>/overview-v1/frames.json
video/reviews/export-<身份哈希>/overview-v1/contact-sheet.jpg
video/reviews/export-<身份哈希>/overview-v1/frames.json
```

每张图片固定 **4×4、16格**，不足16个不同帧时留空，不重复凑格。默认全片均匀采样16帧；需要更多时通过 `--count` 或 `--interval` 指定，自动分页，每页仍为4×4。回执 `sheets` 按页序返回全部图；兼容字段 `sheet` 仅指第一页，不代表全部证据。JSON中每个样本包含图名、格位、真实PTS、相对首帧时间、帧索引和来源SHA-256；保持比例、不裁图，不写URL/凭证。

按检查目的选择范围与密度，先总览、有具体疑点再复核：

- 全片理解、镜头顺序：默认16帧总览；较长内容可明确增加 `--count`，不是每段默认重新检查。
- F04复刻差异、F09疑似漏换/身份或产品漂移：在已定位时间附近用 `--start/--end` 缩小窗口；默认在此窗口均匀取16帧，或用 `--interval` 明确采样间隔。细小部位必要时加 `--details` 查看原尺寸帧。
- F05相邻clip衔接：分别检查前一clip尾部与后一clip头部，再检查导出接点附近；真实剪辑跳切不自动算缺陷。
- 精确裁切：指定短窗口加 `--adjacent`，按真实解码帧顺序取窗口内全部帧，跨页也不降采样。窗口端点包含在内；VFR使用实际PTS，不按平均fps推算相邻帧。

```sh
# 局部密集复核：2秒窗口、0.05秒间隔，可生成多张4×4图
python /absolute/skill/scripts/contact_sheet.py \
  --project /absolute/workspace/video/project.json \
  --run-id actual-run --output-id actual-output --evidence-id local-v1 \
  --start 4 --end 6 --interval 0.05

# 精确边界：取接点前后窗口内相邻帧
python /absolute/skill/scripts/contact_sheet.py \
  --project /absolute/workspace/video/project.json \
  --export-id preview-v1 --evidence-id cut-v1 --start 4.8 --end 5.2 --adjacent
```

源片与结果对照：分别用 node/media 与 run/output（或export）选择器调用，使用同一检查目的、对应窗口及间隔；将两侧 `sheets` 成对送检，并标明“源片/结果”、疑点、对应时间范围及实际采样时间。若存在裁切偏移，显式说明映射后分别设置窗口；不要把不同总时长自动等比例拉齐。按结果 `frames.json` 核对实际命中帧，不因为格位相同就声称时刻精确相同。两侧时长/帧率不同时可能图数不同，缺失部分如实记录。

已知导出timeline的接点前后帧自动加入窗口采样，可额外产生页；来源是该export的不可变快照。`uncoveredJoinTimes`列出本窗口未覆盖的接点；不推断全片所有接点通过。计划接点可能在渲染容差内略偏，精确问题用局部相邻帧核对。外部成片没有timeline时 `joinCoverageKnown=false`，空的未覆盖列表不表示全部接点已检查。

`--times`仍支持显式时刻列表（不能与窗口/间隔/相邻帧模式混用）；按请求时刻或其后的真实帧选择，超出末帧则取末帧，实际时刻见metadata。窗口模式只选择窗口内真实帧，超出视频的end截到末帧，无帧的窗口报错；同一帧去重。每次最多256帧，超过时须缩小范围或调大间隔，不自动降密度、截断或循环调用以绕过限制。16是每张图的布局，不是整次检查的帧数上限。

`--details`保留所选原尺寸帧，回执 `detailFrames`返回路径；拼图仍是缩略图，不能只看拼图就声称原尺寸检查。输出多张图或查看details属于同一检查轮，不增加复核轮预算。

工具的散帧、拼图暂存和未完成下载放在本次独占临时目录，成功或异常退出都会清理（进程被强杀时可能残留，后续按上述任务状态规则处理）。只有完成计数核对和来源映射的图片/元数据才保存为新证据；不会遍历删除旧抽帧或用户文件。已有报告引用的散帧仍保留，不能用新总览图替换后删原件。

## 与验收配合

默认先总览，已有证据直接复用。每个具体疑点最多两次针对性复核，每个来源/版本合计最多两轮补充检查；同轮合并已定位的疑点，不按图数、验收条目或导出重置预算。前后结论冲突或仍不足时记录 `unverified` 并停止，不无限加密、换工具追求确定性。只报告实际观察到的静态缺陷；即使相邻帧检查也不能代替连续播放或语义音画同步验收。工具失败时保留可播放视频并说明局限，不据此反复生成。
上传视频的总览图无需生成 run：先将本地视频登记为 node.media，再用 `contact_sheet.py --project /absolute/workspace/video/project.json --node-id source --media-id source-v1 --evidence-id overview-v1`。node-id/media-id 必须精确匹配；与 run-id/output-id、export-id 三选一。不要为了抽帧伪造生成记录或修改安装的 Skill 脚本。
