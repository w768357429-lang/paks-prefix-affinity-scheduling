# 数据字典（data/processed）

`data/processed/*.csv` 均由 `code/01_run_grid.py`（及 `04_*.py`）生成，每行是**一次运行 × 一个策略**的三 seed 明细或聚合。以下逐列说明含义、单位与取值。

| 列名 | 含义 | 单位/取值 |
|---|---|---|
| `band` | 门宽档位标签（b0/b02/b05/b10/b30/b80/binf） | — |
| `band_abs` | 绝对下限 γ（秒，0.005 = 5 ms） | — |
| `band_rel` | 相对门宽 β（0.8 为默认） | — |
| `block` | 参数扫描的块类型（band / bmax） | — |
| `bmax_scale` | 批量上限缩放系数 | — |
| `burst` | 突发到达的峰值倍数（4× 为 4.0） | — |
| `cache_hit_pct` | 前缀缓存命中率（命中 token 占 prompt token 的 %） | — |
| `chunk` | 固定 prefill 分块大小（token） | — |
| `chunk_free` | 预算落在夹取区间内、未被夹取决定的 prefill 步数 | — |
| `chunk_high` | 被上夹取（c=1024）决定的 prefill 步数 | — |
| `chunk_low` | 被下夹取（c=512）决定的 prefill 步数 | — |
| `chunk_nobudget` | 预算耗尽而回落到 c=512 的 prefill 步数 | — |
| `cluster` | 集群形状：hetero_4_4 / hetero_6_2 / homog_a100 / homog_a10 | — |
| `drain_steps` | 触发 drain 模式（c=1024）的步数 | — |
| `fair_jain` | 三层 goodput 的 Jain 公平指数（1/3 最不公平，1 完全平均） | — |
| `goodput_rps` | 满足联合 SLO 的请求吞吐（requests/s） | — |
| `joint_slo_pct` | 联合 SLO 达成率（同时满足 TTFT 与 TPOT 的请求比例，%） | — |
| `kind` | 微基准的算子类别（prefill / decode / chunk / prefix_*） | — |
| `mem_peak_pct` | 单步 KV 占用的峰值（占该 worker 自身容量的百分比；可 >100%，因 decode 增长越过准入预留） | — |
| `mem_util_pct` | 运行期 KV 占用的平均值（%，cluster 级） | — |
| `mix` | 工作负载族：chat / rag / longctx / batch（见 §2.3 与 Table 1） | — |
| `n_arrivals` | 本次运行的到达请求数（含 warmup） | — |
| `n_done` | 统计窗口内完成的请求数 | — |
| `per_tok_us` | 微基准的单位耗时（微秒/token） | — |
| `pert` | 代价扰动模型：fast / slow（±20%） | — |
| `policy` | 调度策略：vllm / sjf / sarathi / slasched / preble（亲和基线）/ paks（本文设计）/ paks_no*（消融） | — |
| `preemptions` | 每次运行的抢占/重算次数（PAKS 恒为 0） | — |
| `prefix_scale` | 前缀长度缩放（0.5 / 1.0 / 2.0） | — |
| `rate` | 目标到达率（requests/s） | — |
| `sec` | 微基准实测耗时（秒） | — |
| `seed` | 随机种子（0–19；主网格 0–2，20-seed 复核见 exp12） | — |
| `sim_span_s` | 仿真时间跨度（秒） | — |
| `throughput_tps` | 输出 token 吞吐（tokens/s） | — |
| `tier0_slo_pct` | 最严租户层（0.6× 目标）的达成率（%） | — |
| `tier1_slo_pct` | 中间租户层（1.0× 目标）的达成率（%） | — |
| `tier2_slo_pct` | 最松租户层（1.6× 目标）的达成率（%） | — |
| `tpot_mean_ms` | 平均每 token 生成间隔（毫秒） | — |
| `tpot_p99_ms` | p99 每 token 生成间隔（毫秒） | — |
| `tpot_slo_ms` | （若出现）TPOT 目标值（毫秒） | — |
| `tpot_slo_pct` | 仅满足 TPOT 目标的请求比例（%） | — |
| `trace` | 回放用公开 trace：azure_conv / azure_code / burstgpt | — |
| `ttft_mean_ms` | 平均首字延迟（毫秒） | — |
| `ttft_p99_ms` | p99 首字延迟（毫秒） | — |
| `ttft_slo_ms` | （若出现）TTFT 目标值（毫秒） | — |
| `ttft_slo_pct` | 仅满足 TTFT 目标的请求比例（%） | — |
| `x` | 微基准的输入规模（token 数或批量） | — |
| `zipf` | 前缀流行度 Zipf 指数 α（0.0–1.4） | — |

## 缺失值与编码

- 无 NaN 编码：所有 CSV 为全量结果，不包含缺失值占位符。
- `preemptions = 0` 表示零抢占（PAKS 的策略性质），不是缺失。
- `mem_peak_pct > 100` 表示超出该 worker 自身容量（软上限），不是错误。

## 与论文表图的对应

| 论文表/图 | 源 CSV | 关键列 |
|---|---|---|
| Table 7（容量） | exp1_load.csv | joint_slo_pct（90% 插值） |
| Table 8（尾延迟） | exp1_load.csv | ttft_p99_ms, tpot_p99_ms |
| Table 9（消融） | exp4_ablation.csv | joint_slo_pct |
| Table 10（门宽） | exp6_band.csv | joint_slo_pct, cache_hit_pct |
| Table 11（代价扰动） | exp1_load.csv + exp7_sens.csv | joint_slo_pct |
| Table 12（trace） | exp8_trace.csv | joint_slo_pct |
| Table 13（分层公平） | exp1_load.csv | tier0/1/2_slo_pct, fair_jain |
| Table 3（内存） | exp1_load.csv | mem_util_pct, mem_peak_pct, preemptions |
| Table 2（chunk 扫描） | chunk_sweep_seeds.csv | joint_slo_pct, ttft_p99_ms, tpot_p99_ms |
| 20-seed 复核 | exp12_power_check.csv | joint_slo_pct |
