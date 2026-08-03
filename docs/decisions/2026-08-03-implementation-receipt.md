# 实施收据：Codex 工程可信执行系统

版本：2026-08-03.1  
任务：`019fb8ab-7254-7bd3-8b61-d7bc911bc4e4`  
状态：SUCCEEDED（静态规则/文件部署范围）

## 目标与范围

- 项目根：`D:\新建文件夹\Codex 工程可信执行系统`
- canonical：项目根 `AGENTS.md`
- 部署目标：当前机器 `C:\Users\ma dao\.codex\AGENTS.md` 与 UNC 迁移指南
- 明确未修改：`C:\Users\ma dao\.codex\config.toml`、旧会话、provider/API、插件运行态和任何会话数据库

## 实施结果

- Python 3.12 标准库 validator、inventory、deploy、runtime-probe CLI、PowerShell/Bash 启动器和三平台 workflow 已建立。
- 六项调度改进已落实：正交分类、唯一 integration package、动态容量、candidate 绑定、五类 correction packet、validator/deploy 门禁。
- 脱敏对话归档、`archive-trusted-conversation` Skill 和 `codex-sol-luna` 研究记录已写入项目。
- Git 已执行 `git init -b main`；当前分支为 `main`，无 commit、无 remote、未设置项目身份。

## 验证

- `C:\Python312\python.exe -m unittest discover -s tests -q`：27/27 通过。
- `compileall`：通过。
- static-only validator：exit 0；runtime-evidence 保留 UNKNOWN，`static_only=true`，不代表桌面端或子代理能力。
- candidate：`candidate_id=global-rules-2026-08-03.1`、`candidate_kind=complex`、`integration_package_id=integration-global-rules-2026-08-03.1`、`manifest_hash=5af0cac0773cb59634c97ec5417e537671bb45777ff22a0a3daa2a027e3f8561`。
- Appendix A：与根 `AGENTS.md` 的版本、字节数、SHA-256、枚举、容量公式和退出码逐项匹配。
- 全项目（含本地生成收据）UTF-8 无 BOM/LF；敏感模式扫描无命中。

## 部署与回滚

- 写前备份：`.local/deploy-backup-20260803-225200/`
- 原子 `deploy --profile .local/targets.toml --apply`：通过；失败回滚测试通过。
- 部署后项目与目标哈希：
  - `AGENTS.md`：`F054A767147AE25E2D4C26C25585C4E2EE979263A97547F9685C0E2A01B9FCD5`，27,351 bytes。
  - 迁移指南：`85181F54911EA9093CE999CB389D648CFA7D69E1983768F87EB320923923FBBB`，23,182 bytes。
  - `config.toml` 写前/写后：`CBB7D91F1C8A90D6BEF005ADBE0D650B2DCD59699EC86E7B7B70683BA5551E35`，未改变。

## 未验证项

- 未运行真实 `runtime-probe`、子代理/provider/MCP 探针；未重启 Codex，旧任务不会自动刷新规则。
- 未运行远程 GitHub Actions、actionlint；Linux/macOS 仅生成 workflow，未作本机实测。
- `trusted-codex.sh` 因本机无 Bash 未执行；PowerShell 7.6.3 与 Windows Python 3.12 已实测。
