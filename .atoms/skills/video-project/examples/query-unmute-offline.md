# 小猫时间线按需访问：离线验证

真实项目当前 revision 44，七个 clip 原本已经是 muted:false，且已有 film-v1 / film-v2-audio。此次没有改动真实项目、receipt 或成片。只在临时副本中将七个 clip 设置为 muted:true 作为验证起点，再调用脚本恢复为 false；未重新生成或渲染视频。

使用真实项目副本，完整 JSON 仍保留所有运行与快照。读取过程只把以下 CLI 投影送入模型上下文，全文字节统计在子进程内完成。

## 实测 UTF-8 字节数

| 输出/文件 | 字节数 |
| --- | ---: |
| sourceProjectFileBytes | 280622 |
| sourceReceiptFileBytes | 21964 |
| fullCLIResponseBytes | 212008 |
| summaryCLIResponseBytes | 1013 |
| clipsQueryCLIResponseBytes | 1566 |
| patchCLIResponseBytes | 292 |
| receiptQueryCLIResponseBytes | 718 |
| summaryQueryPatchTotalBytes | 2871 |

文件大小按原文件字节计算，CLI 输出按 stdout 的 UTF-8 字节计算（包含换行与临时项目绝对路径）；它们是不同口径，分别列出。正常 summary → query → patch 的总量也单独列出。不估算 tokens 或费用比例。

## 最小操作链

所有请求通过 `project.py --project <临时副本绝对路径>` 的 stdin 提交：

```json
{"operation":"summary"}
```

```json
{
  "operation": "query",
  "entity": "clips",
  "fields": [
    "muted"
  ],
  "limit": 10
}
```

返回七个稳定 clip ID 和 muted 字段，使用响应 revision，而不是猜测版本。

```json
{
  "operation": "patch_timeline_clips",
  "expectedRevision": 44,
  "updates": {
    "cut-1": {
      "muted": false
    },
    "cut-2": {
      "muted": false
    },
    "cut-3": {
      "muted": false
    },
    "cut-4": {
      "muted": false
    },
    "cut-5": {
      "muted": false
    },
    "cut-6": {
      "muted": false
    },
    "cut-7": {
      "muted": false
    }
  }
}
```

修改回执（显示路径已替换；上表是替换前真实 stdout 大小）：

```json
{
  "status": "success",
  "revision": 45,
  "projectPath": "<临时副本绝对路径>",
  "operation": "patch_timeline_clips",
  "affectedIds": [
    "cut-1",
    "cut-2",
    "cut-3",
    "cut-4",
    "cut-5",
    "cut-6",
    "cut-7"
  ],
  "affectedCount": 7
}
```

## 结果与边界

七个 clip 均为 muted:false，新 revision 为 45。逐字段比较确认，除当前 timeline 的七个 muted 与 revision 外，所有实体、运行、采用、创作历史、报告及原导出记录完全不变。查询旧 receipt 使用 metadata 投影，不回传 snapshot 全文。修改 timeline 不会更改旧成片文件，也不会触发新导出；若以后需新成片，应明确用新 export ID 渲染。源视频有没有音轨、成片是否可听，属于另外的技术/视觉声音验收，此次没有声称重新验证音轨。

脚本不是文件权限隔离，Agent 仍须遵守 Skill：正常任务不通过 Editor.read/cat 全文读取底层 JSON。
