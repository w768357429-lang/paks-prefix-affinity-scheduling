# 伦理与数据合规

## 结论

**N/A（不适用）**。本研究是纯离散事件仿真研究。

- 不使用人类受试者、动物实验或个人身份信息；
- 不采集、不处理任何个人数据；
- 合成请求由公开参数与固定种子生成；
- 公开 trace 回放只使用其到达时间与长度分布，不含用户身份信息。

## 与论文正文的一致性

论文 back matter 的 Ethics approval 段写的是同一口径：
"Not applicable. This study evaluates a scheduling policy in a discrete-event
simulator driven by synthetic and publicly available request traces; it involves
no human participants, no animal subjects and no personal data."

## 第三方数据

Azure LLM inference trace 与 BurstGPT 由各自作者按原许可发布，本仓库只提供
下载路径（`data/raw/README.md`），不再分发，也不改变其许可。
