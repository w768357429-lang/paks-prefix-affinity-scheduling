# 预期输出（用于核对"一条命令跑通"）

`python code/01_run_grid.py` 的 1,800 次运行完成后，`code/results/` 与
`data/processed/` 应一致（同一代码、同一 Python/库版本、同一种子）。关键数字：

| 论文位置 | 量 | 期望值 | 来源 |
|---|---|---|---|
| 摘要 / Table 7 | chat 容量（90% 联合 SLO） | PAKS 33.9 req/s（vLLM 28.5、亲和基线 32.9） | exp1_load.csv |
| Table 7 | rag / longctx / batch 容量 | 15.7 / 6.2 / 10.8 | exp1_load.csv |
| Table 8 | chat@40 p99 TPOT | PAKS 65.4 ms（vLLM 125.1、亲和 78.0） | exp1_load.csv |
| Table 3 | chat@50 峰值 KV 占用 | PAKS 41.7%、亲和 68.0%、vLLM 90.4% | exp1_load.csv |
| Table 9 | 消融（chat 两档均值） | PAKS 68.9、去亲和 49.6、去缓存 15.7 | exp4_ablation.csv |
| Table 10 | 门宽 β=0 → 0.8 | chat@40 达 74.2 → 79.5 | exp6_band.csv |
| Table 12 | trace 差值 | conv +2.9–3.8；BurstGPT +2.5 / −3.8 / −4.6；code −2.4–3.8 | exp8_trace.csv |
| 20-seed 复核 | chat 容量差 | +0.87 req/s（95% 区间 [0.36, 1.39]） | exp12_power_check.csv |

若数值不同：先核对 `requirements.txt` 的库版本与 Python 版本，再核对种子
（主网格 seed 0–2；20-seed 复核 seed 0–19）。**不要据此改论文**。

## 关于 trace 块与列

- 公开 trace 不在仓库内（见 `data/raw/README.md`）。**没有 trace 时** `code/01_run_grid.py`
  会打印提示并跳过 `exp8_trace.csv`（162 次运行），其余 **1,638** 次照常执行，论文表 7–13
  的数字不受影响；把 trace 放进 `data/raw/traces/` 后重跑即可补齐 1,800 次。
- 本地重跑验证（2026-12-06）：11 个非 trace 块的行数与数值与 `data/processed` **逐值一致**；
  唯一差异是当时版本在辅助块里多写了一列 `cluster`（这些块都在 4+4 参考集群上），
  该列已在发布版中去除，只有集群形状块（exp2）保留 `cluster`。
