# PAKS: Prefix-Affinity and KV-Cache-Aware Scheduling for SLO-Constrained LLM Serving on Heterogeneous GPU Clusters

**对应稿件版本：v1.0.0（2026-12-06，投稿 The Journal of Supercomputing）**

Repository: <https://github.com/w768357429-lang/paks-prefix-affinity-scheduling>

```bash
git clone https://github.com/w768357429-lang/paks-prefix-affinity-scheduling.git
```

Manuscript version: **v1.0.0** (2026-12-06); repository version: **1.0.0** — keep the two in sync (see `VERSION`, `CHANGELOG.md`).

仓库版本：`1.0.0`（见 `VERSION` 与 `CHANGELOG.md`；远端已上线，标签 `v1.0.0` 随下一次 push 打，命令见 `docs/PUSH.md`）

Junyi Wu, Wenhao Li, Jiayang Chen, Lei He, Bingli Hu

本仓库是上述论文的复现包：一个离散事件模拟器、全部实验网格脚本、以及论文所有表图所依据的结果 CSV。

## 仓库结构

```
paks-prefix-affinity-scheduling/
├── code/
│   ├── paks/              # 模拟器（sim.py 调度/缓存/分块，workload.py 负载生成）
│   ├── 01_clean.py        # raw(参数+种子) -> data/processed（调用 01_run_grid.py 跑 1,800 次运行）
│   ├── 01_run_grid.py     # 主网格本体（12 张表的数据来源）
│   ├── 02_features.py     # data/processed -> code/agg（按 mix/rate/policy 求三 seed 均值/标准差）
│   ├── 03_analysis.py     # code/agg -> output/tables（论文 Table 7–13 的 CSV）
│   ├── 03_figures.py      # 生成论文 8 张图（output/figures）
│   └── 04_*.py            # 稳健性/敏感性/trace 回放/chunk 扫描/20-seed 复核等
├── data/
│   ├── raw/README.md      # 公开 trace 的获取方式（不随仓库分发）
│   ├── processed/         # 论文表图所依据的结果 CSV（17 个）
│   └── DATA_DICTIONARY.md # 45 个字段的含义与单位
├── output/
│   ├── figures/           # 论文 8 张图（PDF，矢量）
│   └── EXPECTED.md        # 预期数字与论文表对照
├── docs/ETHICS.md         # 伦理与数据合规说明
└── run_all.ps1 / run_all.sh
```

## 复现步骤（按顺序）

```bash
pip install -r requirements.txt      # numpy 2.5.4 / pandas 3.1.1 / matplotlib 3.11.2
./run_all.ps1                        # Windows；Linux/macOS 用 ./run_all.sh
# 等价于依次执行：
#   python code/01_clean.py    约 11 分钟（串行），code/results/ 与 data/processed/ 各 12 个 CSV（无 trace 时 11 个）
#   python code/02_features.py 写出 code/agg/*.csv
#   python code/03_analysis.py 写出 output/tables/table7_capacity.csv 等
#   python code/03_figures.py  写出 output/figures/*.pdf
```

每步产出：
1. `01_clean.py`（内部调用 `01_run_grid.py`）→ `code/results/` 与 `data/processed/` 各 **12 个 CSV**，共 1,800 次运行（exp1 360 / exp2 288 / exp3 288 / exp4 90 / exp5 54；辅助 exp6 189 / exp7 72 / exp8 162 / tiers 90 / exp10 36 / chunk 45 / exp11 126）。**未放公开 trace 时为 11 个 CSV、1,638 次运行**，`exp8` 会自动跳过并打印提示。
2. `02_features.py`（包装 `02_aggregate.py`）→ `code/agg/`，按 (mix, rate, policy) 等键求三 seed 均值/标准差。
3. `03_analysis.py` → `output/tables/`，论文 Table 7–13 的 CSV 版本。
4. `03_figures.py` → 论文 Figure 1–8（`output/figures`，矢量 PDF）。

## 预期输出（关键数字，便于一眼核对）

| 论文位置 | 量 | 期望值 |
|---|---|---|
| 摘要 / Table 7 | chat 容量 | PAKS **33.9** req/s（vLLM 28.5、亲和基线 32.9） |
| Table 7 | rag / longctx / batch 容量 | 15.7 / 6.2 / 10.8 req/s |
| Table 8 | chat@40 p99 TPOT | PAKS **65.4** ms（vLLM 125.1、亲和 78.0） |
| Table 3 | chat@50 峰值 KV 占用 | PAKS 41.7%、亲和 68.0%、vLLM 90.4% |
| Table 9 | 消融（chat 两档均值） | PAKS 68.9、去亲和 49.6、去缓存 15.7 |
| Table 12 | trace 差值 | conv +2.9–3.8；BurstGPT +2.5/−3.8/−4.6；code −2.4–3.8 |
| 20-seed 复核 | chat 容量差 | +0.87 req/s，95% 区间 [0.36, 1.39] |

完整对照见 `output/EXPECTED.md`。若重跑不一致：先查 Python/库版本与种子，**不要据此改论文**。

可选实验（各自独立、写入 `code/results/`）：

```bash
python code/04_trace_replay.py     # 需要先按 data/raw/README.md 下载公开 trace
python code/04_band_sweep.py       # 门宽扫描
python code/04_cost_perturb.py     # 代价模型 ±20% 扰动
python code/04_chunk_sweep.py      # 固定 chunk 扫描
python code/04_power_check.py      # 20-seed 样本外复核（680 次运行）
python code/04_sensitivity.py      # 参数敏感性
```

## 数据来源

- **合成负载**：由 `code/paks/workload.py` 按论文 §2.3 的参数生成（Zipf 前缀流行度、log-normal 尾长度、三档 SLO tier）。种子与参数即"原始数据"，可直接重建。
- **公开 trace**：Azure LLM inference trace（conversation / code）与 BurstGPT 由第三方发布，**不随仓库分发**；获取方式与许可见 `data/raw/README.md`。
- `data/processed` 是本仓库自己的实验输出，不是第三方数据。

## 伦理与合规

本研究是纯仿真研究：不涉及人类受试者、动物实验或个人数据；模拟的请求由公开参数合成，trace 回放使用公开发布的聚合 trace。**伦理审批编号：不适用（N/A）**——没有涉及人类或动物的审批需要登记，理由与论文 Ethics 段一致，详见 `docs/ETHICS.md`。

## 引用

```bibtex
@article{wu2026paks,
  title   = {PAKS: Prefix-Affinity and KV-Cache-Aware Scheduling for SLO-Constrained LLM Serving on Heterogeneous GPU Clusters},
  author  = {Wu, Junyi and Li, Wenhao and Chen, Jiayang and He, Lei and Hu, Bingli},
  journal = {The Journal of Supercomputing},
  year    = {2026},
  url     = {https://github.com/w768357429-lang/paks-prefix-affinity-scheduling},
  note    = {Manuscript under review; code and data: https://github.com/w768357429-lang/paks-prefix-affinity-scheduling}
}
```

代码与数据（GitHub）：<https://github.com/w768357429-lang/paks-prefix-affinity-scheduling>

## 许可

- 代码：MIT（`LICENSE`）
- 本仓库数据（`data/processed`、`output/`）：CC BY 4.0（`LICENSE-DATA`）
- 第三方 trace：遵循其原始许可，见 `data/raw/README.md`
