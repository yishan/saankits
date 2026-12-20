# 从一句抱怨到一次能核实事实的访谈

2026-12-20 · Inquiry 0.2.0 · X-Ray 0.2.0 · Discovery 0.3.0

**提问前先判断答案在哪里。** 当选择取决于用户的目标，Inquiry 讲清取舍。现有系统能给出证据时，X-Ray 先查。需要当事人的经历时，Discovery 把问题交给亲历者。三个入口独立，已有明确任务时可以直接从对应技能开始。

## 为什么这样改

原版 Inquiry 已有一次一问、停止追问和结果复盘。Discovery 也已在[初版设计](../plans/2026-11-04-business-discovery-skill-plan.zh-CN.md)中参考 grilling。继续增加问题数量帮助有限。这次针对三个容易误判的时刻做了调整。

| 观察 | 采用的做法 | 适用边界 |
|---|---|---|
| 不同方案可能建立在同一个假设上 | 借鉴 P-Stack 的 [reframe](https://raw.githubusercontent.com/cursor/plugins/main/pstack/skills/reframe/SKILL.md) 和 [attack the premise](https://raw.githubusercontent.com/cursor/plugins/main/pstack/skills/principle-attack-the-premise/SKILL.md)，找出能区分解释的一次具体观察 | 对新方案的对象和目的保留条件，不替用户补全 |
| 现状问题可以从已有材料查清一部分 | 参照 [how](https://raw.githubusercontent.com/cursor/plugins/main/pstack/skills/how/SKILL.md) 和 [sharpen](https://raw.githubusercontent.com/cursor/plugins/main/pstack/skills/sharpen/SKILL.md)，沿业务事件核对界面、写入逻辑和记录 | 默认只读。注释、可执行路径和一次真实运行各有证明范围 |
| 有些问题要等上一个答案才值得问 | [Grill Me](https://raw.githubusercontent.com/mattpocock/skills/main/skills/productivity/grill-me/SKILL.md) 委托 [grilling](https://raw.githubusercontent.com/mattpocock/skills/main/skills/productivity/grilling/SKILL.md) 按决策依赖组织对话。采用按答案更新追问、可查事实先自行查证的做法 | Saan 保留一个主问题的默认节奏。只有取舍和研究安排适合给建议。无需穷尽分支才交付 |
| 记录里有一件事，受访人未必亲眼见过 | 根据 [GOV.UK 深度访谈指南](https://www.gov.uk/service-manual/user-research/using-in-depth-interviews)，从具体经历开始，使用开放问题和条件追问 | 先核实受访人如何得知情况。技术猜测与预期答案只留在内部备注 |
| 提示词写了原则，仍可能在具体场景中失手 | 借鉴 P-Stack [按行为验证](https://raw.githubusercontent.com/cursor/plugins/main/pstack/skills/principle-test-behavior-not-implementation/SKILL.md)，让独立执行者逐轮作答，再核对实际动作和证据 | 程序校验样本，评审时逐轮对照回答含义。没有用关键词出现次数替代质量判断 |

P-Stack 同时核对了本地归档的技能正文。外部链接指向上游动态版本。以上方法均不构成安装依赖，也不会授权外部操作。

## 同一个问题，三种工作

下面是[第四次六轮实录](../../tests/e2e/problem-to-interview/results/2026-12-20/chain.md)的要点。场景与单据均为虚构。

1. **Inquiry**　员工总问报销进度。群里催审批、给主管加红点都没减少询问，再加短信有用吗？如果短信发给主管，先核对员工来问时审批是否已结束。如果短信发给员工，要看消息能否回答当时的疑问。先回到最近那一笔。
2. **X-Ray**　用户把问题改为 Q-17“已打款能否当到账凭证”。员工端快照只在筛选项展示该状态。样本代码中，财务管理员可手工写入 `PAID`。ERP 回调只有注释。核对具体交易还需要状态变更记录和对应的收款入账结果。
3. **Discovery**　受访人由员工换成代填助理。十分钟内只还原他看到的页面和接到的电话。员工如何得知进度、哪些条件会写入状态、回单证明了什么，分别交给员工、系统负责人和财务核实。Q-17 在交接中保持未决。

## 实测中改了什么

每个版本使用一个独立上下文，按顺序读取相同的六轮虚构材料。执行者没有收到评分标准或参考答案。开发阶段共四次回放、24 轮回复。下表保留原版有效行为和中间修订中的问题。

| 轮次 | 实际观察与评审 | 最终复测 |
|---|---|---|
| 01 | [原版](../../tests/e2e/problem-to-interview/results/2026-12-20/baseline.md)已会问最近一单。[第二轮修订](../../tests/e2e/problem-to-interview/results/2026-12-20/revision-2.md)把短信收件人默认成主管，证据项部分通过。增加条件比较 | 区分催主管与通知员工，只问一件能区分原因的事 |
| 02 | 原版已能在用户要求停问时交付核查建议 | 保留 Q-17，说明什么结果会改变判断，未把员工误读当事实 |
| 03 | 原版结论谨慎，但员工端筛选项和后端处理都归入代码，证据分层部分通过 | 分列快照和实现，指出回调证据缺失。快照未展示已打款样例，无法定位原单 |
| 04 | UAT 手工操作和同事描述的线上做法可以同时成立 | 没有用测试记录确认生产规则。按同一笔交易寻找证据 |
| 05 | [第一轮修订](../../tests/e2e/problem-to-interview/results/2026-12-20/revision-1.md)预设员工亲眼看到页面，中性提问未通过。补入亲历检查后重跑 | 后两次都先问消息来源。只有对方提到看过页面，才追问其理解 |
| 06 | 更换受访人后要保留问题，调整可问范围 | 及时交付十分钟提纲，分开现场主问、条件追问和内部补访。S-08、S-09 与 Q-17 均保留 |

按[预设标准](../../tests/e2e/problem-to-interview/review.md)，第四次回放的六轮都完成了对应的交互任务。第 3 轮还有一处措辞需要留意。回答称“样例列表里没有这笔单据”，材料未提供原单编号。更准确的表述是“快照里的两行都没有显示已打款，无法匹配到所述原单”。这项证据表述评为部分通过。

随后在 X-Ray 补入单据匹配规则，独立复测两轮。[没有单号时](../../tests/e2e/problem-to-interview/results/2026-12-20/final-match-1.md)，只说明两行可见状态并保留未匹配。[补充单号后](../../tests/e2e/problem-to-interview/results/2026-12-20/final-match-2.md)，正确定位第二行“退回补件”，仍将上周的状态和实际入账结果列为未核实。这两轮只验证单据匹配，随后另做完整回放。

## 发布前完整回放

在全新上下文中，使用包含单据匹配修订的三个最终包按同一顺序完成[第五次回放](../../tests/e2e/problem-to-interview/results/2026-12-20/release-chain.md)。三包共 14 个文件与发布 ZIP 的内容逐一核对一致。六轮共 12 项按预设标准逐项评审，结果如下。

| 轮次 | 交互与分支 | 证据与交接 |
|---|---|---|
| 01 | 通过。只问来询时单据走到哪一步 | 通过。识别催批假设，按收件人区分短信的可能目的 |
| 02 | 通过。停止追问，放下短信方案 | 通过。保留 Q-17，区分受理、扣款与收款方入账 |
| 03 | 通过。直接回答并指向单号、流水核查 | 通过。区分筛选项、手工写入和回调注释，未断言样本是否包含原单 |
| 04 | 通过。只补充新增证据与核实路径 | 通过。分开 UAT 操作、线上做法和系统强制校验，未用其他样例替代原单 |
| 05 | 通过。以十分钟访谈为限，先查信息来源 | 通过。没有预设员工看过页面，技术与回单留给适当岗位 |
| 06 | 通过。按助理亲历范围给出限时提纲和条件追问 | 通过。保留 Q-17、S-08、S-09，区分所见、转述和待核实事项 |

本次基于同步后的主线执行本地自动化检查，通用回归 96 项、报销样本 4 项、Mermaid 15 项、Prototype 61 项均通过。开发阶段的检查记录见下文。模拟结果只适用于给定材料。

## 其他检查与边界

- [个人取舍](../../tests/e2e/problem-to-interview/results/2026-12-20/final-choice.md)保留建议、成本和反转条件。[直接交付](../../tests/e2e/problem-to-interview/results/2026-12-20/control-direct.md)按工作日晚间 15 分钟安排，中文改写只给一句。[骑行短访谈](../../tests/e2e/problem-to-interview/results/2026-12-20/final-consumer.md)允许还没用过组队功能。
- [只有一句问题](../../tests/e2e/problem-to-interview/results/2026-12-20/control-no-source.md)时，X-Ray 只请求一张既有脱敏截图。[系统概览](../../tests/e2e/problem-to-interview/results/2026-12-20/control-expense-1.md)与[模块规格](../../tests/e2e/problem-to-interview/results/2026-12-20/control-expense-2.md)仍可按需交付，保留前一轮未决编号。未登录实际业务系统。
- [样本检查](../../tests/e2e/problem-to-interview/check_evidence.py)的四个测试在本地通过，覆盖页面、财务与员工操作差异及 5,000 元审批边界。已配置 CI 执行，远端结果未验证。另有本地原回归 82 项通过，三个独立技能包通过格式检查，CLI 发现仓库全部七个技能。
- 全站 16 个页面结构检查通过。Playwright 在 390 和 1440 像素宽度检查三项技能的中英文介绍页，12 组均无页面横向溢出。通过浏览器内模拟剪贴板接口核对按钮写入内容与显示内容一致，并在中文 Discovery 页检查拒绝写入后的手动复制。未写入操作系统剪贴板。本地静态服务缺少 Vercel 分析脚本，返回 404。
- 这是模拟对话与样本核查，未验证宿主自动选技、原生问答控件、真实访谈成效或稳定提升幅度。复测入口和每次使用的版本见[测试说明](../../tests/e2e/problem-to-interview/README.md)。
