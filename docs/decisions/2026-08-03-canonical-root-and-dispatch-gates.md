# 决策记录：项目根 canonical 与调度门禁

版本：2026-08-03.1

## 决策 1：canonical 规则面

本项目将根 `AGENTS.md` 设为唯一 canonical 规则源。`C:\Users\ma dao\.codex\AGENTS.md` 只作为只读导入来源证据，迁移任务不改动它；迁移指南只承载操作、验收和机械生成契约，不复制第二份规则模板。

理由：项目交付需要可审计、可版本化和与源码一起验收的规则面；把外部全局文件当目标会越过用户明确的写入边界，也无法证明项目部署使用了哪一版规则。

## 决策 2：六项调度改进

| 改进 | 可执行约束 | 失败信号 |
| --- | --- | --- |
| 正交分类 | `work_type`、`risk`、WORK `state` 与 `complexity`、`requested_outcome`、`route` 分列且各自枚举化 | 缺失/冲突字段 → 只读 + `UNKNOWN` |
| 唯一集成包 | 一个 task 仅一个 WORK 总账和 `integration_package_id` | 未绑定产物或平行总账 → 不交付 |
| 动态容量 | `min(runtime_headroom, policy_ceiling-active_packages, eligible_ready_count)`，`policy_ceiling=8` | headroom 未验证 → 容量 0 + `UNKNOWN` |
| candidate 绑定 | deploy 前固定 `candidate_kind`（simple/complex/build）、version=1、sha256、排序 entries 与 `manifest_hash` | 候选漂移 → `drift`，阻止 apply |
| correction packet | packet_version=1，五类固定失败，声明证据/修正/验证/回滚 | 字段缺失或 secret-like → `malformed`/`untrusted`; scope_gap 停止原包升级 |
| validator/deploy 门禁 | validator=0、candidate 已绑定、`.local` 目标、dry-run 默认、失败回滚 | 任一门禁未满足 → 不允许 apply |

## 决策 3：Appendix A 机械生成

Appendix A 只保存从根 `AGENTS.md` 提取的稳定锚点、枚举、容量公式、失败类、validator 退出码和源 SHA-256。生成器按固定标记块逐字节重建；哈希、版本、编码或围栏不一致即 `drift`，禁止手改附录。

## 决策 4：外部边界

本包只写项目根规则、项目 trusted-codex.toml、docs 迁移指南与规则/审计记录；不修改全局 `AGENTS.md`、UNC 指南、`config.toml`、旧会话、src、tests、.github、inventory 或任何外部目标。

