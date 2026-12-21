# Saan Kits 跨技能交接协议（Handoff Contract v1）

[English](handoff-contract.md) | **简体中文**

> 本文档定义 `saankits` 系列技能在同一个项目目录内协作时的**文件组织、追溯编号、血缘索引与变更同步约定**。
> 协议分两层渐进采纳：**单独在 CLI/Agent 中使用 1 个或多个技能**时，可直接遵循第 1 层（目录、编号与内容铁律，零额外工具）；接入工作台（如独立的 Saan PM Workbench）时，再由宿主自动维护第 2 层（`.saan/` 机器索引）。**不改变任何单个技能的独立安装与独立运行方式**。

---

## 1. 设计原则

1. **File-first（本地文件为单一事实来源）**
   所有业务内容均以人类可读的标准文件（`.md` / `.yaml` / `.mmd` / `.html`）保存在项目目录中。`.saan/` 下的 JSON 文件仅作为**索引、指纹、血缘与决策辅助层**；删掉 `.saan/` 不丢失任何业务正文，且可由工作台重新扫描重建。
2. **两层渐进采纳（单技能零破坏）**
   - **第 1 层（单用技能即生效）**：目录布局、追溯编号（`S-NN` / `Q-NN` / `FR-*` / `AC-NN`）与三条内容铁律完全不依赖 `.saan/`。哪怕你只在 Claude Code / Codex / Antigravity 里手动串联几个技能，按第 1 层约定执行也能保证跨步交接不断档、不串号；
   - **第 2 层（工作台/流水线托管）**：`.saan/manifest.json` 与 `.saan/decisions.json` 无需手写，由工作台或自动化脚本扫描生成，用于驱动 Stale 检测、增量同步和一键打包。用户在终端手动跑完若干技能后，工作台打开同一目录即可自动识别并接管。
3. **三条内容铁律（源自端到端验证）**
   - **未决事项不丢失**：上游标出的 `Q-xx` 必须沿用原编号流向下游，下游不得擅自补值或抹掉；
   - **已决结论不回退**：已确认的业务结论与文案（如原型 `confirmed_text`）不得被下游重新改回草稿态或被覆盖；
   - **不编造**：材料中未提及的指标、技术栈、角色或规则必须保留为 `Q-xx`，而不是由模型补全。

---

## 2. 推荐项目目录结构

工作台创建新项目时采用以下推荐布局；打开**既有非标准目录**（例如用户手动跑完若干技能的目录）时，工作台通过文件特征扫描并在 `.saan/manifest.json` 中登记实际相对路径，不强制移动用户文件。

```text
<project-root>/
├── .saan/
│   ├── manifest.json          # 项目元信息、产物索引、文件指纹与血缘依赖
│   ├── decisions.json         # （可选）工作台拍板的 Q-xx 决策日志
│   └── runs/                  # （可选）单次技能执行日志与校验快照
├── sources/                   # 原始输入材料（S-01, S-02...：简报、会议纪要、截图等）
├── 00-xray/                   # saan-xray：存量系统简报、模块地图、现状规格
├── 01-inquiry/                # saan-inquiry：问题澄清记录、暂定判断与回看条件
├── 02-discovery/              # saan-discovery：调研底稿（D-xx）、访谈提纲、缺口清单
├── 03-prd/                    # saan-prd-writing：PRD / 需求规格说明书 / 变更说明
├── 04-diagrams/               # saan-diagram：*.yaml, *.svg, *.png, *.html, *.wb.json, *.result.json
├── 05-mermaid/                # saan-mermaid：*.mmd, controls.txt, review.md
├── 06-prototype/              # saan-prototype：prototype.html 及 prototype/ 源码目录
└── exports/                   # 导出的离线评审包（review-bundle.html/.zip）与研发交接包
```

---

## 3. 跨产物追溯编号规范

所有跨技能引用统一使用以下 ASCII 前缀编号（正则可无歧义提取）：

| 前缀 | 含义 | 典型产出技能 | 解析正则 | 沿用规则 |
|---|---|---|---|---|
| `S-NN` | 原始输入材料 / 证据来源 | 用户放入 `sources/` | `\bS-\d{2,}\b` | 编号固定，全链路只读引用 |
| `X-NN` | 存量系统现状基线 / UI-代码差异 | `saan-xray` | `\bX-\d{2,}\b` | 供调研与变更 PRD 引用 |
| `D-NN` | 调研底稿 / 二次整理文档 | `saan-discovery` | `\bD-\d{2,}\b` | PRD 须回溯原始 `S-NN` 核对 |
| `I-NN` | 推导项（由原文推出、待评审确认） | `saan-discovery` | `\bI-\d{2,}\b` | 写入 PRD 时保留推导来源标记 |
| `Q-NN` | 待确认事项 / 冲突 / 缺口 | `discovery` / `prd` / 下游审查 | `\bQ-\d{2,}\b` | **全局唯一、只增不复用**；下游原号沿用，新发现顺延编号 |
| `FR-[A-Z]?\d{2,}` | 功能需求与业务规则 | `saan-prd-writing` | `\bFR-[A-Z]?\d{2,}\b` | 图示、控制点清单、原型规则与追溯表直接引用 |
| `AC-NN` | 验收场景 | `saan-prd-writing` | `\bAC-\d{2,}\b` | 原型 `scenarios.json` 与 `trace.md` 逐项映射 |

### `Q-xx` 表格解析约定（Markdown）

为了兼顾人类可读与工作台自动解析，PRD 与调研底稿中的待确认事项表推荐保持标准 Markdown 表格，第一列为 `Q-NN` 编号：

```markdown
| 编号 | 待确认问题／冲突 | 影响章节与规则 | 需要的依据或决策 | 负责人／状态 |
|---|---|---|---|---|
| Q-02 | 新预约的最小提前量…… | FR-C08、FR-B04 | 先明确决策人，再定数值 | 建议：评审主持人；高；冲突未决 |
```

工作台按以下规则提取每条 `Q-xx`：
- **ID**：第一列匹配 `^Q-\d{2,}$`；
- **摘要**：第二列正文；
- **关联规则**：从第三列提取所有 `FR-*` / 章节引用；
- **原始状态**：从最后一列提取状态关键词（如 `未解决` / `冲突未决` / `待确认` / `未讨论` / `已确认` / `已关闭`）。

---

## 4. `.saan/manifest.json` 规范（Schema v1）

`.saan/manifest.json` 记录项目内所有受管产物的路径、SHA-256 指纹与上下游血缘关系，是工作台实现 **Stale（过期）检测** 与 **局部增量同步** 的核心数据结构。

```json
{
  "schema_version": 1,
  "project": {
    "id": "room-booking",
    "title": "会议室预约与改期",
    "playbook": "greenfield",
    "language": "zh-CN",
    "created_at": "2026-11-05T10:00:00+08:00",
    "updated_at": "2026-11-05T15:30:00+08:00"
  },
  "artifacts": {
    "s-01": {
      "kind": "source",
      "source_id": "S-01",
      "path": "sources/brief.md",
      "sha256": "d6cbbce0...",
      "depends_on": []
    },
    "d-01": {
      "kind": "discovery",
      "skill": "saan-discovery",
      "skill_version": "0.2.0",
      "path": "02-discovery/discovery-room-booking.md",
      "sha256": "7ebbbced...",
      "depends_on": [
        { "artifact_id": "s-01", "sha256": "d6cbbce0..." }
      ],
      "updated_at": "2026-11-05T11:00:00+08:00"
    },
    "prd-main": {
      "kind": "prd",
      "skill": "saan-prd-writing",
      "skill_version": "1.0.0",
      "path": "03-prd/prd.md",
      "sha256": "3b0409b3...",
      "depends_on": [
        { "artifact_id": "s-01", "sha256": "d6cbbce0..." },
        { "artifact_id": "d-01", "sha256": "7ebbbced..." }
      ],
      "updated_at": "2026-11-05T12:00:00+08:00"
    },
    "diag-swim": {
      "kind": "diagram",
      "skill": "saan-diagram",
      "skill_version": "1.5.1",
      "path": "04-diagrams/room-booking-swim.yaml",
      "sha256": "42b137a4...",
      "outputs": {
        "svg": "04-diagrams/room-booking-swim.svg",
        "png": "04-diagrams/room-booking-swim.png",
        "html": "04-diagrams/room-booking-swim.html",
        "whiteboard_dsl": "04-diagrams/room-booking-swim.wb.json",
        "result_json": "04-diagrams/room-booking-swim.result.json"
      },
      "depends_on": [
        { "artifact_id": "prd-main", "sha256": "3b0409b3..." }
      ],
      "validation": {
        "status": "passed",
        "exit_code": 0
      },
      "updated_at": "2026-11-05T13:00:00+08:00"
    },
    "mmd-state": {
      "kind": "mermaid",
      "skill": "saan-mermaid",
      "skill_version": "1.2.1",
      "path": "05-mermaid/booking-state.mmd",
      "sha256": "3213e8b6...",
      "outputs": {
        "controls": "05-mermaid/controls.txt",
        "review": "05-mermaid/review.md"
      },
      "depends_on": [
        { "artifact_id": "prd-main", "sha256": "3b0409b3..." },
        { "artifact_id": "diag-swim", "sha256": "42b137a4..." }
      ],
      "updated_at": "2026-11-05T14:00:00+08:00"
    },
    "proto-main": {
      "kind": "prototype",
      "skill": "saan-prototype",
      "skill_version": "1.0.0",
      "path": "06-prototype/prototype/manifest.json",
      "sha256": "9a18e4c1...",
      "outputs": {
        "html": "06-prototype/prototype.html",
        "trace": "06-prototype/prototype/trace.md",
        "scenarios": "06-prototype/prototype/scenarios.json"
      },
      "depends_on": [
        { "artifact_id": "prd-main", "sha256": "3b0409b3..." }
      ],
      "validation": {
        "status": "passed",
        "exit_code": 0
      },
      "updated_at": "2026-11-05T15:30:00+08:00"
    }
  }
}
```

### 字段说明

- `project.playbook`：当前项目采用的场景剧本，枚举值：
  - `greenfield`（从 0 到 1 新功能）
  - `legacy-change`（存量系统改造，X-Ray 起手）
  - `quick-change`（局部需求变更，直奔 PRD + 原型）
  - `ad-hoc`（单点画图 / 澄清）
- `artifacts.<id>.kind`：枚举值 `source` | `xray` | `inquiry` | `discovery` | `prd` | `diagram` | `mermaid` | `prototype`。
- `depends_on`：记录**生成/上次同步该产物时**所消费的上游产物 `artifact_id` 及其当时的 `sha256`。

### Stale（过期）判定规则

工作台监听文件变更并实时计算当前文件的 `current_sha256`：

1. 若某产物 `B` 的 `depends_on` 中，任意上游产物 `A` 满足 `A.current_sha256 != B.depends_on[A].sha256`，则 `B` 标记为 **`stale`（待同步）**；
2. 若上游产物 `A` 已被删除或无法读取，则 `B` 标记为 **`broken_dep`（上游缺失）**；
3. 当用户触发「同步更新 `B`」且 Agent 完成局部修订后，工作台刷新 `B.sha256` 并将 `B.depends_on[A].sha256` 更新为当前 `A.current_sha256`，清除 `stale` 标记。

---

## 5. 未决事项拍板与同步协议（`.saan/decisions.json`）

当 PM 在工作台的 `Q-xx` 台账面板里对一条待确认事项拍板时，遵循**两步提交**，确保 File-first 原则不被破坏：

1. **记录结构化决策**（写入 `.saan/decisions.json`）：

```json
{
  "schema_version": 1,
  "decisions": [
    {
      "id": "Q-02",
      "status": "resolved",
      "resolution": "新预约最小提前量定为 2 小时；不允许预约当前时刻之前的时段。",
      "decided_by": "行政负责人 + 业务代表（评审会确认）",
      "decided_at": "2026-11-06T14:20:00+08:00",
      "affected_rules": ["FR-C08", "FR-B04"],
      "applied_to": ["prd-main"],
      "pending_sync": ["diag-swim", "mmd-state", "proto-main"]
    }
  ]
}
```

2. **落盘到正文 + 触发下游增量同步**：
   - 工作台调用 `saan-prd-writing`（局部修订模式），将 `Q-02` 的结论写回 `03-prd/prd.md` 的对应规则（`FR-C08`、`FR-B04`）与附录 B（状态改为 `已确认` 并附决议），展示 Diff 给 PM 确认；
   - `prd.md` 落盘后 `sha256` 变化，工作台自动将依赖它的 `diag-swim`、`mmd-state`、`proto-main` 标为 `stale`；
   - PM 点击「同步下游」，工作台把**变更摘要（本次解决的 `Q-02` + `prd.md` Diff）**作为增量上下文喂给对应技能，只做局部更新，不整篇重写。

---

## 6. 各技能输入 / 输出与校验契约

下表对齐 7 个技能的现有实现，工作台据此决定「如何调用、读哪些文件、如何展示校验状态」：

| 技能 | 典型上游输入 | 核心主产物（`path`） | 附属产物（`outputs`） | 机器校验信号 |
|---|---|---|---|---|
| `saan-xray` | 代码库 / 运行系统 / 截图 | `00-xray/*.md` | 模块地图 / 现状规格 | 无外部脚本（人工核对） |
| `saan-inquiry` | 模糊问题 / `sources/` | `01-inquiry/*.md` | — | 无外部脚本 |
| `saan-discovery` | `sources/` / `00-xray/` | `02-discovery/*.md` | 访谈提纲 / 缺口清单 | 解析 `D-xx` / `I-xx` / `Q-xx` |
| `saan-prd-writing` | `sources/` / `02-discovery/` / `00-xray/` | `03-prd/*.md` | — | 解析 `FR-xx` / `AC-xx` / `Q-xx` |
| `saan-diagram` | `03-prd/*.md` | `04-diagrams/<slug>.yaml` | `.svg` / `.png` / `.html` / `.wb.json` / `.result.json` | 读取 `<slug>.result.json` 的 `exit_code`（`0` 通过、`1` 布局错、`2` 未确认业务发现）与 `findings` |
| `saan-mermaid` | `03-prd/*.md` / `<slug>.yaml` | `05-mermaid/<slug>.mmd` | `controls.txt` / `review.md` | `check_mermaid.py` 退出码与控制点审查结果 |
| `saan-prototype` | `03-prd/*.md` | `06-prototype/prototype/manifest.json` | `prototype.html` / `trace.md` / `scenarios.json` / `worst-case.json` | `check.py` 退出码（`0` 干净、`1` 必须修改、`2` 业务发现） |

> **关键约定**：当 `saan-diagram` 或 `saan-prototype` 的校验脚本返回退出码 `2`（业务发现 / unconfirmed findings）时，工作台应将其展示为**待 PM 裁决的业务提醒**（可一键转为新 `Q-xx`），**严禁**要求 Agent 为了让检查通过而擅自篡改上游 PRD 或已确认文案。

### 统一安全与语义 Lint 规则

全套 Saan Kits 共享两层质量门禁：

- **安全与输入层（全部为 `error`，命中即阻断）**：
  - **`SEC-1` 颜色与样式白名单**：`saan-diagram` 的 `fill`、`stroke`、`color`（及 `brand`/`system_color`）只允许 `#rgb`/`#rrggbb` 或预定义色板 key，`saan-mermaid` 与 `saan-prototype` 主题色只允许 `#rgb`/`#rrggbb`，禁止引号、尖括号、分号、`url(` 与内联 `style`。
  - **`SEC-2` 文件名与 slug 校验**：所有 spec 文件名和输出 slug 强制匹配 `^[a-z0-9][a-z0-9-]*$`，禁止 `..`、斜杠、空格及 HTML 特殊字符，防止路径穿越和属性逃逸。
  - **`SEC-3` 模板插值强制转义**：`render.py` 和 `build.py` 中拼入 SVG/HTML 的所有动态字段必须经过 `html.escape(..., quote=True)`，原型模板动态内容须经 `c.esc(...)` 转义。
  - **`SEC-4` 原型危险协议拦截**：`saan-prototype`（及 `saan-mermaid` `click` 指令）禁止 `javascript:` / `vbscript:` / `data:text/html` 协议、透传原始字符串的内联事件（`on*=`、`eval`、`new Function`）与未加白名单的外部脚本。
- **产品语义层（结构/关键词脚本 + Agent 审查）**：
  - **`SEM-1` 异常与空状态覆盖（`error`）**：凡涉及列表、表单、异步调用的 PRD 或原型，必须显式定义“空状态、加载失败、无权限、异常回退”中的关键场景，禁止只交顺畅流程（Happy Path）。
  - **`SEM-2` 量化验收指标（`error`）**：每个核心需求必须挂至少一个可测指标（耗时、准确率、报错率、人工介入率等），命中“提升体验 / 更流畅 / 优化效率”且无数字（或未显式挂入 `Q-xx`）时直接报警。
  - **`SEM-4` AI 与确定性边界（`warn`）**：涉及 AI/自动化的文档必须回答三件事：哪些步走硬规则、哪些步交模型、模型不确定或失败时谁来接管兜底。
  - **`SEM-5` 开放问题挂账（`warn`）**：正文出现“待确认 / TBD / 暂定”时，必须附带责任人或决策节点，否则提醒不允许进入正式评审。

---

## 7. 对外交付包规范

工作台基于 `.saan/manifest.json` 一键生成两类标准导出物，均存放在 `exports/`：

1. **离线评审包（`exports/review-bundle-<date>.html` 或 `.zip`）**
   - 自包含零外链，包含：项目概览、当前 PRD 正文、内嵌 SVG 图示与 Mermaid 图、可切换角色/场景的交互原型（iframe / 内联）、以及当前未解决的 `Q-xx` 评审清单。
   - 若存在 `.wb.json`，一并提示或打包供导入飞书画板。
2. **研发交接包（`exports/dev-handoff-<date>/`）**
   - 包含：`HANDOFF.md`（汇总锁定版 `FR-xx`、验收表 `AC-xx`、残余 `Q-xx` 风险声明与阻塞项）、最新 PRD、状态图/控制点、以及原型 `trace.md` 与 `rules.js`，可直接作为 Coding Agent 的输入上下文。
