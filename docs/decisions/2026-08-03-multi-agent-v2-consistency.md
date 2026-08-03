# multi_agent_v2 一致性收据

日期：2026-08-03  
结论：满足条件后可行

## 已确认运行时事实

结构化读取 `C:\Users\ma dao\.codex\config.toml` 与只读 checker 均返回：

```toml
[features.multi_agent_v2]
enabled = true
max_concurrent_threads_per_session = 9
```

本机 V2 语义为单会话总线程上限，包含 root，因此配置上限对应 `1 root + 8 children`。该配置事实不替代新任务中的正式 `spawn_agent` 返回、任务回执或协作树验收。

## 项目契约

`trusted-codex.toml` 的 `[runtime.multi_agent_v2]` 与兼容的 `[contracts.multi_agent_v2]` 均固定为：

```toml
surface = "features.multi_agent_v2"
enabled = true
total_session_limit = 9
root_included = true
max_children = 8
```

项目 validator 会拒绝缺失、8/9 颠倒或双表面不一致的契约；迁移指南和根 `AGENTS.md` 使用同一解释。

## 验证

- `check_multi_agent_config.py`：`status=ok`，实际 `max_concurrent_threads_per_session=9`。
- Python 3.12 全量测试：28/28 通过。
- static-only validator：exit 0。
- 项目 canonical、指南、TOML 和测试文件：UTF-8 无 BOM、LF；Appendix A 与根规则哈希匹配。
- 未修改实际 `config.toml`、旧会话或运行时进程；未声称已实际创建 8 个 children。
