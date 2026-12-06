# 把本目录推成 GitHub 仓库

本机没有 `git`，以下命令请在装有 git 的机器上执行（或 GitHub Desktop）。

```bash
cd paks-prefix-affinity-scheduling
git init
git add .
git commit -m "PAKS v1.0.0: simulator, experiment grid, paper tables and figures"
git branch -M main
git remote add origin https://github.com/<your-account>/paks-prefix-affinity-scheduling.git
git push -u origin main
git tag -a v1.0.0 -m "PAKS v1.0.0 (manuscript v1.0.0, 2026-12-06)"
git push origin v1.0.0
```

推之前确认：

- `git status` 里**不应**出现 `code/results/`、`code/agg/`、`output/figures/*.png`（已在 `.gitignore`）；
- `README.md` 第一屏的 "Manuscript version" 与 `CITATION.cff` 的 `version` 一致（当前均为 1.0.0）；
- 仓库名与论文标题关键词一致（当前 slug：`paks-prefix-affinity-scheduling`）；
- 建好远端后，把仓库 URL 补进 `CITATION.cff` 的 `repository-code` 字段。

## 与论文版本同步（坑④）

每次改稿：改 `VERSION` → 改 `CITATION.cff` 的 `version` → README 顶部 "Manuscript version" 同步 →
`CHANGELOG.md` 记一行 → 打同名 tag。四者不一致会被机检判 FAIL。
