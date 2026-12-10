# 分层架构图

> 用 `uv run scripts/render.py --guide layers` 输出本文；起步模板用 `--init <示例名>`。

## 分层架构图（`layout: layers`）
参照 diagram-design 的 layer stack（层叠）与 high-level（贯穿竖条）两种类型，改成中文平台总体架构的版式。从左到右五条轨道：

| 轨道 | 写法 | 渲染 |
|---|---|---|
| 主体分层 | `layers[].label` + `layers[].blocks` | 每层一整块低饱和粉彩圆角外框（层名在左上角框内），内部区块按 `w` 权重分宽、等高对齐 |
| 右侧列 | `side[].sections` | 集成网关、内外部系统等跨层元素；`span: [起始层, 结束层]` 对齐到层，不写 span 就按条目数分配高度 |
| 两侧贯穿栏（可选，默认不画） | `rails.left` / `rails.right` | 仅在用户明确需要表达安全/法规等跨层约束时添加；每侧合并为一条通高圆角竖条、文字居中竖排 |

区块（block）的几种写法：
- **普通区块**：`{title, items, cols, w}`。纯白微阴影面板配粉彩浅底条目；`cols` 不写时按宽度自动排；条目写 `……` 会画成虚线"可扩展"块。
- **工作台区块**：加 `tab: 调度工作台`，在区块顶部加一条同色系粉彩角色入口标签，下面是该角色的服务。
- **能力链区块（可选）**：需要把流程嵌进分层时可写 `stages: [{title, steps: [...]}, …]`；普通能力层优先使用常规堆叠区块保持视觉统一。
- **重点能力区块**：`kind: special`，浅橙底，图例名称取 `special.label`；声明了 `special.prefix` 时，标题以它开头（R5）。

配色遵守统一配色纪律（`--guide style`）：各层自动循环低饱和多彩粉彩外框（浅底深字），内部面板纯白微阴影——
- 右侧 section 写 `owner: internal` → 浅蓝粉彩底 + 品牌细描边 + 600 深色字；`owner: external` → 更轻一档浅底 + 柔浅描边 + 500 深色字，整体轻量统一又可一眼区分。
- `core: true` 可以加在区块、工作台、能力链阶段或单个条目上，全图 ≤3 处（F1）。
- `vertical: true` 的 section 条目竖排（如集成网关的应用/数据/接口/消息总线）。

连线：分层图默认不画层间连线（层叠本身就表达了依赖）。只有跨列集成关系才用 `links`，例如集成网关 ↔ 外部系统的双向"集成"箭头：`{from: integ, to: ext, kind: bidir, label: 集成}`。端点可以是层 id、带 id 的区块、side 列或 section id，两端必须左右相对、间距 ≥40px（K1，renderer 会自动给有连线的两列留足间距）。

预算（diagram-design layer stack）：**最多 6 层**（D2），每个区块 ≤12 个条目（D1），超出就拆成"总图 + 分层子图"。`width` 默认 1160（紧凑型 1040 左右），内容多时加大，不缩字号。

**分层架构图写法**（完整示例见 `assets/biz-platform.yaml`）：

```yaml
layout: layers
title: 智慧物流服务平台
width: 1040                       # 默认 1160
special: {label: AI 能力}          # 重点能力在本图里表示 AI
layers:                           # 自上而下，≤6 层（默认不加两侧 rails）
  - id: ui
    label: 展示层
    blocks:
      - {w: 3, items: [货主门户, 司机端, 仓管端]}
      - {w: 2, items: [调度大屏, 运营看板]}
  - id: svc
    label: 应用层
    blocks:
      - {tab: 调度工作台, title: 核心调度服务, core: true, w: 1.4, cols: 2, items: [运单管理, 路径规划, ……]}
      - {tab: 货主中心, title: 托运服务, items: [在线下单, 轨迹查询, ……]}
  - id: cap
    label: 能力层
    blocks:
      - {title: 订单中心, cols: 1, items: [运单拆合, 计费报价, 状态流转]}
      - {title: 履约跟踪, core: true, cols: 1, items: [实时定位, 电子围栏]}
  - id: tech
    label: 技术层
    blocks:
      - {title: 统一技术底座, items: [规则引擎, 账号权限, ……]}
      - {title: AI 能力平台, kind: special, items: [智能派单, 路径优化]}
side:                             # 跨层的右侧列
  - id: integ
    w: 72
    sections:
      - {title: 集成网关, vertical: true, span: [ui, tech], items: [应用集成, 数据同步, 开放接口]}
      - {title: 第三方AI能力, kind: special, span: [infra, infra]}
  - id: ext
    w: 124
    sections:
      - {title: 内部系统, owner: internal, items: [仓储 WMS, 运输 TMS]}
      - {title: 外部服务, owner: external, items: [地图导航, 支付通道]}
links:
  - {from: integ, to: ext, kind: bidir, label: 集成}
```

## 接口标注

`links` 可以写清两侧传什么：`{from: integ, to: ext, kind: bidir, line: solid, label: 财务推送与回写}`。

- 文字放不进两列之间的缝时，自动逐字竖排在箭头上方；也可以写 `label_orient: vertical | horizontal` 指定。
- 想每个外部系统一条说明时，把 `links` 的端点写成对应的 section id。
- `system_style: unified` 可以把内部、外部系统画成同一种颜色。
- 核心区块里的条目自动用白底，保证和浅蓝底分得开。
