# 规则与迁移来源审计

审计版本：2026-08-03.1

## 只读核查范围

目标项目：`D:\新建文件夹\Codex 工程可信执行系统`。首轮核查使用 PowerShell 7.6.3；当时项目根仅有 `.github/`、`src/`、`tests/`，尚无根 `AGENTS.md`、`trusted-codex.toml` 或 `docs/`。项目目录未发现 `.git` 元数据，因此本包不作提交、回滚或清理操作。

## 来源证据

| 来源 | 用途 | SHA-256 | 备注 |
| --- | --- | --- | --- |
| `C:\Users\ma dao\.codex\AGENTS.md` | 当前全局规则只读来源 | `878942BC2BA842020AF9CF9080FC1A657D54BC0E596CB81ADBDC40419BB7B8D7` | 规则版本 2026-08-01.2；未修改 |
| `C:\Users\ma dao\.codex\migration-backups\runtime-rules-20260728-230800\CODEX_GLOBAL_RULES_MIGRATION_GUIDE.md` | 结构化迁移指南来源 | `80008756D0FE8085035F2A536815842AD85F2A4758AD7581047EF43537AAA070` | 选取的最新短版指南；内容导入后升版并改为项目根 canonical |
| `C:\Users\ma dao\.codex\migration-backups\migration-20260725-222833-lifecycle\CODEX_GLOBAL_RULES_MIGRATION_GUIDE.md` | 备用历史来源 | `F59F8E2E782791D0C1428E3471D45582181774D504BD83BCCDA61D89B8FBB4F2` | 未写入，仅用于来源对照 |
| `C:\Users\ma dao\.codex\migration-backups\agents-guide-rewrite-v2-20260728-203839\CODEX_GLOBAL_RULES_MIGRATION_GUIDE.md` | 备用历史来源 | `E33A5076B81A1F5455C7DA2E7F290FCD8AC5D3397FB443FD9182322B63DD2611` | 体积较大；未写入，避免复制第二份模板 |

## 导入与改写边界

- 根 `AGENTS.md` 保留当前全局规则 G0–G7，并追加 G8 项目根 canonical 与六项调度改进；版本统一为 2026-08-03.1。
- 迁移指南保留来源指南的目的、授权、备份/哈希、PowerShell 7、Headroom、CodeGraph、插件恢复、QuickDesk、WORK、迁移顺序、验收和报告章节；第 11 节改为项目根 canonical 说明，第 15 节新增六项调度契约。
- Appendix A 不是手写规则模板，只有由根文件提取的稳定锚点、枚举、容量公式、失败类、validator 码和源哈希；其生成/验证算法已写入指南。
- `trusted-codex.toml` 仅声明项目内 canonical、candidate、correction、validator 和 deploy 门禁；不复制或覆盖全局 `config.toml`。

## 未知项与限制

- 桌面端是否已加载项目根规则、运行时是否具备真实 agent 路由，当前包未做外部重启或代理调用，仍为 UNKNOWN；需用户在新任务中手动重启后按指南动态验收。
- 本机 Python 为 3.8.6，未提供 `tomllib`，因此本轮未用 Python 解析器验证 TOML；文件采用标准 TOML 语法，最终应在项目目标 Python 版本（≥3.11）或等价解析器下复核。
- 规则已对齐用户计划的正交三元组（`complexity`、`requested_outcome`、`route`）、`policy_ceiling=8` 的动态容量、simple/complex/build candidate、五类 correction（implementation_defect/verification_defect/scope_gap/environment_blocker/transport_unknown）以及 scope_gap 升级门禁。现有 src 实现若仍使用旧枚举，需由代码包单独更新；本包不修改 src。
- 没有修改外部全局文件、UNC 指南、`config.toml`、旧会话或任何工作区外目标。

