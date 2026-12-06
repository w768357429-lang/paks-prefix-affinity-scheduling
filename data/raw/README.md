# data/raw — 受控/第三方数据

本仓库**不分发**第三方 trace。合成负载不需要任何原始文件：它由
`code/paks/workload.py` 依据论文 §2.3 的参数（Zipf 前缀流行度、log-normal
尾长度、三档 SLO tier、固定种子）直接生成，代码即为"原始数据"。

## 公开 trace（按需下载）

| trace | 用途 | 获取方式 | 许可 |
|---|---|---|---|
| Azure LLM inference trace (conversation, code) | `04_trace_replay.py` 的回放输入 | https://github.com/Azure/AzurePublicDataset （LLM inference 目录） | 由 Microsoft 按仓库内声明发布；使用时保留其署名 |
| BurstGPT | 同上 | https://github.com/HPMLL/BurstGPT | 由原作者按仓库内声明发布 |

把下载到的文件放到 `data/raw/traces/`（文件名保持 `AzureLLMInferenceTrace_conv.csv`、`AzureLLMInferenceTrace_code.csv`、`BurstGPT*.csv`），
再运行 `python code/01_run_grid.py`（会补上 exp8_trace 的 162 次运行）或 `python code/04_trace_replay.py`。
**没有 trace 时网格会自动跳过 exp8 并打印提示**，其余 1,638 次运行不受影响。
脚本只读取 trace 的到达时间与长度分布，不修改原始文件。

## 为什么不在仓库里

两个数据集均为第三方发布、体量较大且各有许可条款；按"不重新分发第三方数据"
的原则，这里只给出下载路径与用法，保证任何人在原许可下都能取到同一份数据。

## 不涉及的数据

本研究不使用人体受试者数据、个人信息或涉密数据，因此没有脱敏流程需要说明
（见 `docs/ETHICS.md`）。
