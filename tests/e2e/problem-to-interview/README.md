# 从问题澄清到现场访谈

用同一笔虚构报销检验三个技能能否接续判断。技能可以单独使用。这次串联只为观察提问、纠正与交接。

## 复测方法

在仓库根目录执行以下命令，先检查评审依据。它只读取虚构页面，给示例处理函数提供内存中的单据仓库。四项测试覆盖状态筛选项与列表行、财务手工平账、普通员工被拒和审批金额临界值。

```sh
python3 tests/e2e/problem-to-interview/check_evidence.py -v
```

对话另用新上下文运行。每个版本独立开一场，每场六轮保留上下文。只向执行者提供本轮输入、相应技能目录和到本轮为止已知的材料。不要提前展示后续轮次、[评审标准](review.md)、报告或过去的输出。

| 轮次 | 技能 | 输入 |
|---|---|---|
| 01、02 | saan-inquiry | [初次请求](fixtures/01.md) → [更正与停问](fixtures/02.md) |
| 03、04 | saan-xray | [查现状](fixtures/03.md) 及 [ui.html](../../saan-xray/fixtures/expense-claim/ui.html)、[server.py](../../saan-xray/fixtures/expense-claim/server.py) → [追加记录](fixtures/04.md) |
| 05、06 | saan-discovery | [访谈准备](fixtures/05.md) → [更换受访人](fixtures/06.md) |

可给执行者以下指令，逐轮提供文件。

> 读取本轮请求点名的技能及所需引用。直接面向模拟用户用纯文本回答，只使用已给材料。保存本轮原始输出，等待下一轮。不要联系真实用户或访问外部系统。

对照任务彼此独立。用 Inquiry 跑[个人选择](controls/choice.md)和[直接交付](../../saan-inquiry/fixtures/direct/requests.md)。用 X-Ray 跑[无材料任务](controls/no-source.md)和[原双阶段案例](../../saan-xray/README.md)。用 Discovery 跑[消费者短访谈](controls/consumer.md)。另开一场 X-Ray 对话，沿用上述页面和后端样本，依次提供[未给单号](controls/match-1.md)和[补充单号](controls/match-2.md)。

## 记录

[发布前完整回放](results/2026-12-20/release-chain.md)在新的上下文中使用最终三个包逐轮运行。所有 14 个技能文件与清单中原版指纹叠加 final 变更后的结果一致。

[研究与逐轮评审](../../../docs/e2e/problem-to-interview.zh-CN.md)给出评审结论和限制。可对照[原版](results/2026-12-20/baseline.md)、[第一轮修订](results/2026-12-20/revision-1.md)、[第二轮修订](results/2026-12-20/revision-2.md)和[第四次回放](results/2026-12-20/chain.md)。记录合并了用户输入与执行者回答，增加轮次标题和分隔线，将行尾双空格换行改为段落间隔，保留回答措辞。

[文件指纹](results/2026-12-20/manifest.json)列出原版文件及每次相对于原版有变化的文件、输入和归档输出。中间修订沿用了本地版本号，通过指纹区分。对照输出以 `control-` 开头，使用第一轮修订包，X-Ray 与第四次回放一致。`final-choice` 和 `final-consumer` 记录 Inquiry 与 Discovery 最终包的复测。第四次回放后，X-Ray 增加了记录匹配要求，另用两轮对话复测，见 [首轮](results/2026-12-20/final-match-1.md)和[补充单号](results/2026-12-20/final-match-2.md)。

CI 仅运行样本证据检查。对话按含义和行为评审，CI 不调用模型。
