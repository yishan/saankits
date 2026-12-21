# Saan PRD Writing

[English](README.md) | **简体中文**

把需求简报、调研记录、既有规格和原型整理成可供产品、设计、研发和测试评审的 PRD。支持简版 PRD、局部变更说明和完整需求规格说明书三种形态，未指定形态时允许用户互动式选择。

`SKILL.md` 使用英文作为统一指令入口。[介绍页](https://kits.yishan.app/prd-writing/)预置中英文，首次按浏览器语言显示；右上角分别通过语言、外观图标打开下拉菜单，选择中英文或跟随系统、浅色、深色。主题首次跟随系统，手动选择会保存在当前浏览器。实际交互和交付物优先使用用户指定的语言，否则沿用请求语言。

技能版本：**1.4.0**。

## 安装

在包含本技能的 Saan Kits 仓库根目录执行：

```bash
npx skills add yishan/saankits --skill saan-prd-writing
```

默认安装到当前项目。也可以把完整的 `skills/saan-prd-writing/` 复制到目标 Agent 的技能目录。模板、参考说明和示例都在包内，无需安装其他 Saan 技能。

## 怎样使用

简版 PRD：

```text
用 saan-prd-writing，为采购申请批量归档写一份简版 PRD。
只保留现状、目的（含可测指标）、业务设计说明与规则、边界情况与验收标准，未决事项按需列出。
```

完整规格：

```text
用 saan-prd-writing，把这些需求简报、评审记录和原型整理成中文需求规格说明书。
沿用资料中的业务术语，覆盖项目背景、系统边界、功能详情、非功能需求和设计约束。
本轮先交付草稿，未决事项集中列出，附上可追溯到规则的验收检查。
```

局部变更：

```text
用 saan-prd-writing，为采购申请列表增加批量归档编写一份局部变更说明。
根据附件整理条件、字段、状态变化、取消与失败结果，引用既有项目基线。
不确定的批量上限和处理中失败规则列为待确认。
```

修订现有文档：

```text
用 saan-prd-writing，把这次评审决定合入现有 PRD。
保留原有章节及无关内容，更新受影响的规则、界面说明、字段和验收检查。
已被明确替代的旧规则记录为修订，不与新规则同时生效。
```

可以直接提供现有材料，无须先把所有空白补齐。指定交付范围、目标读者和来源优先级，有助于控制写作粒度。输出遵循用户指定语言，未指定时沿用请求语言。

## 产出怎样组织

| 层级 | 组织方式 |
|---|---|
| 简版 PRD | 现状 → 目的（含可测指标） → 业务设计说明与规则 → 边界情况与验收标准 → 待确认事项（按需） |
| 完整文档 | 文档控制与修订历史 → 引言 → 项目概况 → 系统概述 → 功能需求 → 非功能需求 → 总体设计约束 |
| 功能详情 | 模块职责与流程 → 业务描述 → 界面设计 → 业务字段 → 功能约束；需要时补充其他信息 |
| 具体规则 | 条件／触发 → 校验与处理 → 数据／状态结果 → 反馈或异常 |
| 交付检查 | 从确定规则派生验收场景；冲突和缺口进入待确认事项 |

起草新需求而未指定形态时，技能会结合材料规模给出建议，并允许用户在**简版 PRD**、**局部变更说明**和**完整需求规格说明书**之间互动式选择。简版 PRD 省略独立的界面表、五列字段表、非功能矩阵与设计约束章，仍保留显式状态流转、非顺畅边界覆盖、可测目标和可追溯验收标准。小变更使用变更模板，不强制展开六章。字段表保留「字段名称、数据类型、长度／格式、必填、备注」五个基础列。业务字段不自动推导为物理数据库设计。

图用于说明系统边界、业务流转或交互时序。图、原型、字段表与规则中的角色、字段和状态需要一致。未提供视觉稿时，可以交付结构与交互说明，其状态仍是设计输入。

## 模板与示例

| 资源 | 中文 | English |
|---|---|---|
| 简版 PRD | [简版模板](../../skills/saan-prd-writing/templates/brief.zh-CN.md) | [Brief PRD](../../skills/saan-prd-writing/templates/brief.en.md) |
| 局部变更说明 | [变更模板](../../skills/saan-prd-writing/templates/change.zh-CN.md) | [Change specification](../../skills/saan-prd-writing/templates/change.en.md) |
| 完整需求规格说明书 | [完整模板](../../skills/saan-prd-writing/templates/specification.zh-CN.md) | [Full specification](../../skills/saan-prd-writing/templates/specification.en.md) |

- [采购申请批量归档：输入](../../skills/saan-prd-writing/examples/bulk-archive/input.zh-CN.md) → [写作示例](../../skills/saan-prd-writing/examples/bulk-archive/prd.zh-CN.md)。这是包内的虚构局部变更示范。
- [会议室预约与改期：新需求输入](../../tests/saan-prd-writing/fixtures/room-booking/request.md) → [独立试写产物](../../tests/saan-prd-writing/results/2026-11-04/room-booking/prd.md)。完整规格验证案例保留在仓库测试目录，不作为技能默认输入。
- [验证记录](validation.zh-CN.md)说明实际执行过程、发现、通过范围和限制。

## 事实、建议与待确认事项

来源中的已确认要求、历史做法、讨论选项和未决冲突分别记录。新草稿不会继承来源模板的发布状态、签字、性能值、安全等级、技术架构或服务承诺。

例如，已经明确「校验不通过时整批中止」，并不能推定「处理过程报错时整批回滚」。后者缺少依据时，需要作为单独问题保留。建议文案、默认值和技术方案也需要清楚标记，不能通过界面表或验收表变成已确认规则。

完整规格核对性能、稳定性、安全性、扩展性、运行环境和其他质量要求；缺少材料时写清所需依据。只有确有依据时才判定不适用。

## 来源与方法

本技能沿用经确认的融合结果：需求规格模板提供章节顺序、模块到功能的组织方式和字段表；六份 Axure 原型提供具体对象、动作、条件、状态及数据流转的表达方式。验收关联、来源追溯和显式待确认项是此次补充的质量措施。

原始模板的第六章仅出现在目录中，因此本技能补充了设计约束的编写提示。提示不代表恢复了原文缺失的项目规则。原始文件、私有地址和详细业务摘录没有打入技能包；示例全部为虚构数据。

## 检查 Markdown 规格

在独立安装的技能目录运行。单稿检查无需其他技能。交接时只加入需要继承全部问题记录的同范围底稿，已有确认清单时再加入文案比对。

```bash
python3 scripts/check_prd.py examples/bulk-archive/prd.zh-CN.md
python3 scripts/check_prd.py /project/prd.md --upstream /project/brief.md --confirmed /project/approved.json --json
python3 scripts/check_prd.py --selftest
```

| 级别 | 典型问题 | 处理 |
|---|---|---|
| 必须修改 | 重复定义、验收引用断开、结果列为空、上游问题记录丢失 | 根据行号核对来源和格式，修正后重跑 |
| 业务发现 | 已决问题重新待定、临时解释影响规则、确认文案消失 | 列出证据和需要的决策，保留未决状态 |
| 建议 | 缺少直接验收关联、文档结构未完整识别 | 检查间接覆盖，按需补引用 |

退出码 1 表示存在必须修改项，2 表示有业务发现且无必须修改项，0 可以包含建议，3 表示输入错误。各级问题可能同时出现。脚本只读文件，使用 Python 3.9+ 标准库。省略可选参数时不核对上游或确认清单。确认清单使用含 `confirmed_text` 字符串数组的 JSON 对象。

详见[规则与识别边界](../../skills/saan-prd-writing/references/lint.md)和[案例复核与误报记录](../../tests/saan-prd-writing/results/2026-12-21/lint-review.zh-CN.md)。业务条件、数量和数据效果仍需对照原文。

## 第二层业务语义审查

写作时，先从来源推导一个成功场景和相邻的边界场景，再分别写规则与验收。修订时，沿改动检查受影响的旧规则和验收。仅评审时保留原稿，可以这样提出请求。

> 对照需求简报和评审记录审查这份 PRD。按必须修改、业务发现和建议给出原文位置、反例及处理意见，保留原 Q 编号，不改文件。

交付前由智能体对照来源检查数量与处理范围、角色与数据权限、状态与操作权限、失败后的数据效果、未决条件与验收结果。逐处核对确认文案对应的事件和控件。即使 lint 没有提示或没有 Python，也要检查适用范围。明确只要求 lint 时仅返回静态结果。

长文档可在检查命令后加 `--review-index`，获取 JSON 中的定义和引用行号。索引不包含所有无编号段落。智能体合并同一问题的证据，说明排除误报或调整级别的依据。脚本退出码保持原义。修改后重跑 lint 并复测反例和相邻正常场景。

详见[审查步骤](../../skills/saan-prd-writing/references/semantic-review.md)和[案例实测](../../tests/saan-prd-writing/results/2026-12-21/semantic-review.zh-CN.md)。

## 依赖与边界

- 核心流程为文本写作，无外部服务或可执行运行依赖。
- 读取 `.rp` 需要环境具备可靠解析方式或可访问的导出物。本技能不附带通用 Axure 解析器，也不保证直接读取任意 `.rp`。
- 截图只证明所见内容；字符串提取可能包含隐藏和历史内容。部分读取不会被表述成完整原型或生产行为验证。
- `saan-discovery` 可补充调研，`saan-diagram` 或 `saan-mermaid` 可协助画图；均非必需依赖。
- Word/PDF 排版、飞书访问与发布需要对应工具及任务授权。默认交付可编辑 Markdown，不自动修改外部系统。
- 已写成规则、通过文档检查、实现完成和真实业务验收是不同状态。

## 包目录

```text
saan-prd-writing/
  SKILL.md
  agents/openai.yaml
  scripts/check_prd.py
  references/lint.md
  references/semantic-review.md
  references/source-handling.md
  templates/brief.zh-CN.md
  templates/brief.en.md
  templates/specification.zh-CN.md
  templates/specification.en.md
  templates/change.zh-CN.md
  templates/change.en.md
  examples/bulk-archive/input.zh-CN.md
  examples/bulk-archive/prd.zh-CN.md
```

## 更新记录

### v1.4.0

新增**简版 PRD** 模板（`templates/brief.zh-CN.md`、`templates/brief.en.md`），覆盖现状、目的、业务设计说明与规则、边界情况与验收标准及按需待确认事项；未指定文档形态时支持用户互动式选择简版、局部变更说明或完整规格。

### v1.3.0

在 `check_prd.py`、模板与语义审查中新增 `SEC-2` 文件名/slug 校验及产品语义层规则：`SEM-1` 异常与空状态覆盖、`SEM-2` 量化验收指标、`SEM-4` AI 与确定性边界、`SEM-5` 开放问题挂账。

### v1.2.0

在起草、修订和只读评审中加入五类业务语义审查，逐处核对确认文案。Markdown lint 可选输出编号索引。

### v1.1.0

增加独立的 Markdown lint，区分必须修改、业务发现和建议，支持按需对照上游问题与确认文案。

### v1.0.3

完整规格与变更说明都沿用来源及问题编号，验收场景关联规则。决策写回原行，局部修订时标明需要同步的产物。 [交接协议](../handoff-contract.zh-CN.md)

### v1.0.2

- 技能描述末尾新增 `Triggers on:` 中英文触发词列表，帮助智能体更准确地选用本技能；原先括号中的中文关键词并入该列表。

### v1.0.1

- 补充显式状态机要求，避免分散拼接隐式状态机：跨功能读取或变更的状态在模块级（跨模块共用时在 3.2）集中定义状态列表（标明初始态、终态）与状态流转表或状态图（当前状态 × 触发／角色／条件 → 目标状态、非允许状态下的拒绝处理、失败或取消时状态保持不变），各条功能约束直接引用。
- 补充多条件校验顺序的写法：同一操作存在多项校验且校验先后会影响用户所见提示或退回状态时，若来源未规定顺序，应列为待确认事项，避免下游画图或原型自行排定。

### v1.0.0

- 初始发布，包含中英文完整规格与局部变更模板、来源与不确定性处理说明，以及采购申请批量归档示例。

回到 [Saan Kits](../../README.zh-CN.md)。

[介绍页语言与外观验证](../site-preferences-validation.zh-CN.md)
