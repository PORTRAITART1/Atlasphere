# 本地成片上报与聊天交付

无需先上传 OSS。现有 Remotion 使用本地 `path/local_path` 上报视频，thinking 会把它转为聊天里的 `output_file` 卡片，由产品已有文件预览链路处理。这里复用同一协议；“上报本地文件产物”不等于“只在文字回复中贴本地路径”。

整段生成工具已经上报过视频时，使用它原有的交付结果，不重复上报。以下用于 `render.py` 产生或 `register_external.py` 已归档登记、尚未上报的 MP4，不调用生成器或 Remotion，不重新渲染。

## 执行顺序

1. 渲染或外部成片登记返回 `success` 后，用 summary → query exports 核对该 export 的 `output.path`、`output.sha256` 和 `delivery`。若为 `unrecorded`，先按 film.md 恢复登记对应的原 render 或 external receipt。不得从逻辑 filename 猜本地路径。
2. 根据实际验收报告选标签：`full-preview`（素材齐全但可能有缺陷或未验证）、`partial-preview`（缺少部分剧情/素材）、`accepted-final`（已完成成片验收）。脚本不做视觉验收，不能凭渲染成功或计划时长选 accepted-final。
3. 通过当前聊天的 `Terminal.run` 调用本 Skill 的绝对脚本路径：

```sh
python /absolute/skill/scripts/deliver.py \
  --project /absolute/workspace/video/project.json \
  --export-id preview-v1 \
  --label partial-preview \
  --filename "晨露与溪水_预览_v1.mp4"
```

交付时用 `--filename` 指定简短、面向用户的“内容标题_可选时长或预览标记_版本.mp4”，沿用用户语言；不把内部验收标签、export ID 或哈希作为展示名。未指定时使用项目标题与导出序号。脚本在 `deliveries/<exportId>/<可读名称>.mp4` 创建交付文件（优先硬链接，不支持时复制），上报此路径，让卡片名与页面下载名一致；不移动原 MP4、不修改导出快照。此文件属于长期交付依赖，不能作为临时文件清理。首次名称保存在 delivery 回执，恢复时始终复用，即使传入新名称也不改名、不重复上报；已有交付不自动迁移。

脚本读取已登记 export 的真实本地路径、核对 SHA-256，使用 `ArtifactsReporter.async_report` 发送 running → success（`artifact_type=video`、`data_name=inline_video`、`path/local_path=交付MP4绝对路径`）→ end_marker。不需要 bucket，不触发 OSS 上传，也不修改 project、export、采用或 round。运行时必须有 MetaGPT 和当前聊天提供的 `METAGPT_REPORTER_URL`；回调缺失时明确报错，不能把无回调当成功。不要手填密钥或全文读取配置。

4. 最终 `status=success` 表示 artifact 回调及 end_marker 已得到成功响应；`displayVerified=false` 明确表示没有验证浏览器展示。执行 [Skill 的共用收尾步骤](../SKILL.md#delivery-and-composition-boundary)，按[文件规则](files-and-evidence.md#临时文件规则)处理本轮临时文件；复用已有 artifact 时也适用。随后按正常 `RoleZero.reply_to_human` / 团队最终回复流程，说明完整预览、部分预览或验收通过成片及其缺陷，让 thinking 注入视频卡片。最终回复以视频卡片为入口，不用原样展示内部本地媒体路径。不要编造 HTTP URL，也不要只返回沙箱文件路径来冒充交付。
5. 若当前运行环境无法确认卡片可见，明确“成片已上报，卡片展示待确认”。本地文件必须属于当前聊天可读取的 workspace；开发机上的 `/Users/...` 路径不能发给另一个生产沙箱充当可访问产物。

最终回复优先呈现视频卡片，并从最终报告提取下述简短验收结论；不限定句数，不因简短而省略结论。详细检查过程留在报告。完成必要验收和上报后结束，不重复检查或等待用户催促。

完成消息必须保留下面的团队验收结论；简短或面向用户不构成省略容差判定的理由。不附加采样点数量、音量算法、采用关系或逐项验收表。只看过总览/抽帧就写“抽样检查”，不得写“逐帧检查通过”；没有音轨只能说明无音频，不能证明画面没有字幕。

## 首次完成前的验收与修复

首次调用 `finish_task` 前完成以下顺序，不等负责人追问；复用已有证据，遵守 execution.md 的检查次数与生产轮数限制：

1. 对照原始用户要求检查最终候选：完整解码、画面时长；要求保留原声时核对音轨内容和时间轴；要求保留镜头/动作节奏时，利用已有可用工具检查时间序列、镜头顺序及音画对应。静态抽样、时间戳连续或像素变化候选不能证明连续动作/语义同步。工具不支持的项目直接记未验证，不无限检查。
2. 已确认且可修复的缺陷先修复，再复验受影响项；例如恢复匹配的原音轨。局部合成可解决时不重新生成。容差内时长差或未验证项本身不触发修复、补帧、变速或重做；真实生成缺陷遵循原有修正轮次规则。
3. 用最终文件写验收报告，区分修复及复验结果、可接受偏差、残留缺陷和未验证项。将同一简短结论同步到既有共享上下文，并用于首次完成回复；不把“报告已写”当作已经汇报。

## 团队验收交接

结束前，把简短验收结论传给任务负责人（如 Mike），不能只留在本地报告。使用现有团队汇报或 `finish_task.reply_message`；若它同时对用户可见，保持简洁，不另造消息流程：

- 说明实际修复及复验结果；无需修复时说明无需修复，不制造修复步骤。
- 给出目标与实测画面时长、绝对/相对偏差，以及按默认 ±2.5%（含边界；用户明确要求精确时长时除外）的通过/不通过结论。音轨/容器时长不代替画面时长。
- 将**可接受偏差、已观察到的真实缺陷、未验证项**分开；写明交付类型、已用生产轮数，以及是否存在需要重做的具体缺陷。不要把未验证写成失败，也不要从时长差推断内容缺失。
- 容差内明确说明“时长项通过，无需因该偏差重做”；没有其他已观察到的可修复缺陷时，说明“交付现有预览并结束，不因未验证项重做”。真实漏换、关键内容缺失、音画错位仍独立处理，遵循剩余轮次与停止规则。

例如：“完整预览已交付，已用1轮。目标12秒，实测画面11.708333秒，差0.291667秒（2.43%），在±2.5%内，时长项通过，无需因此重做。未观察到关键片尾缺失；连续动作未完整验证，不据此判失败或追加生成。”仅在这些事实确已核实时使用；有原声覆盖不足或其他真实缺陷仍须说明。详细证据保留在报告中。

## 失败与恢复

进度另存于 `<project.json 所在目录>/deliveries/<exportId>.json`，关联 export ID、本地路径、内容哈希、标签和 reporter UUID。保留原 MP4、render receipt 与 delivery receipt，不重新生成或渲染。按需查询：

```json
{"operation":"query","entity":"receipt","receiptPath":"deliveries/preview-v1.json","fields":["exportId","stage","label","localPath"]}
```

- `pending`：尚未发送上报。配置正确聊天回调后重跑同一命令。
- `reporting`：请求可能已被服务端接收，结果未知。普通重跑返回 `report_unknown`，不会盲目重复上报。先核对聊天/回调记录，确需补报时加 `--retry-report`。复用同一 UUID 和文件名，但服务端不一定保证幂等，不承诺绝不重复卡片。
- `reported`：success 回调已确认，恢复时只重发 end_marker，不重复视频 success 事件。
- `complete`：重复执行只返回原回执，不再次上报；这是先前回调完成记录，不是卡片展示或文件永久可访问的证明。

标签是当前验收结论，不是文件身份。复核后可用同一 export ID 将 `full-preview` 更新为 `accepted-final`；只更新 receipt 的标签，保留 UUID、文件名和上报进度，已经完成的交付不会重复发卡。标签必须反映实际检查结果，改标签不代表脚本替你完成验收。

报告失败时明确“已渲染，本地成片已保留；聊天交付未确认”，说明当前 stage。receipt 绑定原 export 和文件哈希，不能跨聊天直接复用；同一聊天的命令回调地址变化不改变 export 身份。若真实需要公网分享 URL，可另用环境已有发布工具；本流程不把 OSS 设置为前置条件。

## Remotion 交付恢复

Remotion Skill 的回执位于返回的 `receipt_path`（版本目录 `out/renders/<export_id>/`），不要求另外出现 `video/deliveries`。检查回执及实际聊天事件，不能仅凭目录是否存在判断可恢复。保留版本 MP4、日志、回执及程序管理的锁；上报直接引用版本文件，不引用可被下一次导出覆盖的固定路径。

- 新成片或改文案创建新版本；始终使用返回的 `output_path` 做外部归档并保留依赖。
- 交付恢复通过后台 `Terminal.run` 执行 `promo-video-production/scripts/render.py`，用 stdin JSON 传回原 `export_id`、promo_dir、尺寸和方向；同版本恢复不重新渲染，已 reported 不重发视频 success。
- pending 可补交付；unknown 先核对原任务、聊天和回调证据，不当成失败重新生成。确需补报才显式传 `retry_report=true` 与具体 `recovery_evidence`，相同 UUID 不能保证服务端绝对去重。
- `render_status=complete` 与 `delivery_status=reported` 分开判断；缺回调或 ACK 未知时说明已保留成片、交付未确认，不虚称成功。

旧版本缺此回执时不伪造 complete、不覆盖历史素材。先核对已有成片和聊天上报记录；仅确认未上报的已归档成片才按前文 deliver.py 交付。所有路径执行同一次有限收尾。

## thinking 兼容边界

已核对本地 `mgx-thinking/mgx_thinking/chat.py`：

- `_process_artifacts_callback` 接收 running/success。
- `_process_artifacts_inline_media` 将视频加入 pending 队列，并登记本地视频路径。
- `_build_pending_media_insert` 生成 `output_file`，使用 `src_path`，无 CDN 时不要求 `url`。
- 旧回复路径与 native `RoleZero.finish_task` 最终回复均使用统一的待交付媒体注入；正文中提及本地路径不等于已展示卡片。

交付协议不变，但需要配套部署包含 native 最终回复媒体注入修复的 thinking 版本，仅更新 MetaGPT 哈希不足以修复旧 thinking 的正文卡片缺失。`has_preview=true` 只说明 App 预览正在运行，不能据此清空待交付视频；native 发给用户的最终回复照常注入卡片，旧团队回复仍保留角色路由约束。验收应分别确认聊天正文视频卡片、实际播放和下载，右侧文件预览不等于正文卡片已出现。历史已发送的纯文字消息不会自动补卡；展示失败时保留原视频及交付记录，定位对应回复链路，不盲目重复上报。
