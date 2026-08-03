规则版本：2026-08-03.1

# Codex 全局规则迁移指南

指南修订：2026-08-03.1

## 1. 目的与结论

本指南用于把全局工作规则安全迁入另一台电脑，并分开管理规则、配置、工具、权限和运行时验收。默认结论是“满足条件后可行”：迁移前必须只读核查目标环境，写入前必须有用户授权、同步备份、哈希和无并发证据。它不会自动刷新旧任务，也不会自动重启桌面应用、切换模型、复制认证或覆盖完整配置。

规则文件只是新任务的输入来源，不等于运行时已加载；文件存在、TOML 可解析、角色文件存在或界面名称都不能单独证明运行时路由成功。迁移完成后由用户手动重启桌面端并新建可丢弃任务验收。当前机器的真实运行结果优先于来源电脑记录；资料不足时写“信息不足”，不得猜测。

## 2. 作用域、授权与保留内容

- 本项目 canonical 规则为项目根 `AGENTS.md`；从项目根到当前目录逐层发现规则时，`AGENTS.override.md` 可能遮住同层文件，保留 override，不因文件存在宣称已加载。`C:\Users\ma dao\.codex\AGENTS.md` 仅是本次只读来源证据，禁止由本项目任务修改。
- 只迁移用户明确指定的规则和最小配置增量。保留目标机认证、账号、提供方、base_url、MCP、插件、项目设置和未知配置；禁止复制完整 config.toml、会话数据库、凭据、私密网址或插件私有目录。
- 项目根规则与指南修订均为 2026-08-03.1。指南不再内嵌第二份 AGENTS 模板；Appendix A 只保留由项目根 `AGENTS.md` 机械生成的摘要与哈希。跨机器有本地变体时只合并不冲突条款，冲突交给用户决定。
- “你看着办”只授权在用户指定范围内选择。新增依赖、环境或锁文件只能在开发授权且确有必要时进行，必须同步变更清单；提交、推送、合并、发布、付款、外发敏感信息、删除或覆盖外部资源、强制覆盖远端历史均要另行明确授权。

## 3. 迁移前只读审计

使用目标机当前安装的 PowerShell 7，先记录 pwsh 版本和路径、目标文件是否存在、字节数、修改时间、SHA-256、编码/BOM/换行、ACL、全局或项目 override 是否存在，以及脚本、MCP 和 CLI 的真实状态。不要输出认证、令牌、提供方地址、会话正文或其他敏感值。

对 config.toml 使用目标版本支持的结构化 TOML 解析器，核对 [features.multi_agent_v2] 是否为精确基线：

```toml
[features.multi_agent_v2]
enabled = true
max_concurrent_threads_per_session = 9
```

本机已验证的映射是 total-session 上限 9，包含 root，因此最多 8 个 children；这不替代正式 `spawn_agent` 请求、真实返回、任务回执、运行时身份或协作树复核。该事实只用于项目契约和静态审计，不证明重启后运行时仍接受 total=9。若存在 model_catalog_json，把它当作配套依赖，核验键的路径、文件可读性、JSON 结构以及 Luna/Sol 的 max 声明没有被重复的 xhigh 替代；无法确认就不改并报告。若发现旧的 agents.max_threads 或同名冲突，停止并交回用户，不用正则把文本外观当成结构化解析结果。

迁移前将两份目标文件和 config.toml 的写前哈希记入工作记录；写入前再次计算目标文件哈希，任何并发漂移立即停止。并行只读检查必须分别收集结果，某一项失败不能掩盖其他项。

## 4. 同步备份与回滚

备份是本地、同步、不可通过共享盘取得的副本。创建带时间戳的私有目录（推荐 <CODEX_HOME>\migration-backups\agents-guide-rewrite-v2-<timestamp>），复制目标文件，生成文件级 SHA-256 清单，并关闭 ACL 继承，只给当前用户完整控制。备份完成后重新哈希，清单与源文件必须一致；不要把凭据写入清单。

只使用 apply_patch 编辑规则或指南。若文件写后需要回滚，必须同时满足：当前文件哈希仍等于本次写后哈希、备份文件哈希仍等于清单哈希、没有后来人的并发改动。config.toml 回滚始终恢复完整原文件，不删除某个已有表，也不假定某个键由本次迁移创建。哈希漂移、ACL 失败、备份不完整或状态未知时停止，不覆盖后来修改。

## 5. PowerShell 7 操作细节

Windows 优先 pwsh，只有真实不兼容证据才回退旧版 powershell 并报告版本和原因。首次调用检查安装位置和版本；复杂或多行命令用 pwsh -NoProfile -File，短命令注意外层 shell 对 $变量、$() 和引号的展开。出现 ParserError 先检查命令拼装和引号，不能直接归因于 PowerShell 7；相对路径失败先核实当前目录和目标存在性。并行命令逐项登记并逐项检查，不用首项失败推断整批失败。

## 6. Headroom（非敏感长文本）

运行时实际暴露 headroom_compress 时，预计超过约 1200 token 的日志、命令输出、文件内容、网页/RAG 或重复上下文先压缩，保存返回 hash；需要完整原文再用对应的 headroom_retrieve 取回。密钥、令牌、密码、凭据和用户要求逐字保留的内容禁止压缩；工具未暴露、调用失败或字段不完整时记录“不可用/未返回”，不得把 hash 当原文或声称已压缩。

### 6.1 独立 MCP 部署

仅在用户明确要求安装或恢复 Headroom 时执行，推荐独立 MCP，不接管 API 请求，也不改 model_provider、任一 base_url、供应商切换或会话数据库。官方来源为 Headroom 项目主页/源码（https://github.com/headroomlabs-ai/headroom）和 PyPI headroom-ai（https://pypi.org/project/headroom-ai/）；在隔离虚拟环境中安装：

```pwsh
$venv = Join-Path $HOME '.headroom-venv-mcp'
if (-not (Test-Path -LiteralPath $venv)) { python -m venv $venv }
$python = Join-Path $venv 'Scripts\python.exe'
& $python -m pip install 'headroom-ai[mcp]'
& $python -m headroom.cli --help
& $python -m headroom.cli mcp serve --help
```

不得运行 headroom deploy、headroom wrap codex、headroom unwrap codex、headroom init ... codex、headroom mcp install 或会自动写入配置的安装器。确认原配置已解析且不存在同名条目后，才可按目标版本 Schema 合并一个最小 MCP 表；不要重新排序或重写其他配置：

```toml
# 合并片段：仅新增独立 MCP，不覆盖完整 config.toml。
[mcp_servers.headroom]
command = 'C:\Users\<WindowsUser>\.headroom-venv-mcp\Scripts\python.exe'
args = ["-m", "headroom.cli", "mcp", "serve"]
env = { HEADROOM_WORKSPACE_DIR = 'C:\Users\<WindowsUser>\.headroom\mcp-standalone', HEADROOM_TELEMETRY = "off" }
```

在新建可丢弃任务中确认工具是否真实暴露，再用人工生成的非敏感长文本调用压缩并按 hash 取回，核对原文一致。代理不可达提示可以记录为工具的运行时结果，但不能把它解释为本地压缩成功或失败的替代证据。交接材料的压缩门槛同样为约 1200 token；该数值是操作门槛而非逐字要求。不自动压缩每个请求，也不迁移旧会话。

## 7. CodeGraph

进入新项目目录、用户给出项目路径、索引提示未初始化/过期，或要检查工作区外项目时，先确认真实脚本存在，再按目标路径运行。脚本缺失、执行策略阻止或条件不足要如实报告；不得固定单一路径、假称已初始化或自动绕过执行策略。

```pwsh
$codexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$script = Join-Path (Join-Path $codexHome 'scripts') 'ensure-codegraph.ps1'
$pwsh = Get-Command pwsh -ErrorAction SilentlyContinue
if (-not $pwsh) {
  Write-Error "PowerShell 7 不存在，无法运行 CodeGraph 脚本。"
} elseif (Test-Path -LiteralPath $script) {
  & $pwsh.Source -NoProfile -File $script -Path '<项目路径>'
} else {
  Write-Error "CodeGraph 脚本不存在：$script"
}
```

## 8. 插件恢复

只有用户明确要求恢复、找回或重新安装插件时才执行。先定位并检查恢复脚本，不存在就报告缺失；执行策略阻止时等待用户明确的受信脚本授权，不自动绕过。Windows 命令如下：

```pwsh
$codexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$script = Join-Path (Join-Path $codexHome 'scripts') 'restore-plugins.ps1'
$pwsh = Get-Command pwsh -ErrorAction SilentlyContinue
if (-not $pwsh) {
  Write-Error "PowerShell 7 不存在，无法运行插件恢复脚本。"
} elseif (Test-Path -LiteralPath $script) {
  & $pwsh.Source -NoProfile -File $script
} else {
  Write-Error "插件恢复脚本不存在：$script"
}
```

脚本缺失时，仅在用户明确要求检查状态的情况下使用真实 CLI 的 plugin list 或 plugin marketplace list 做只读核对；检查结果不等于恢复成功，不自动安装、更新或删除插件，也不复制插件私有目录。

## 9. QuickDesk 远程控制

仅在用户明确要求 QuickDesk 或远控且当前授权包含该动作时使用。先检查本机主程序和已配置 MCP，再在有限超时内确认进程和连接端点；已正常运行时不重复启动，路径、端口、设备名和连接方式以本机真实配置为准。连接后先读取设备/会话状态并做无破坏确认，再执行已授权动作；不显示、记录或外传访问码、Token 或其他凭据。迁移、静态检查和验收不得因本节自行启动远控或改变外部状态。

## 10. 唯一 [WORK] 记录与路由标准

复杂任务、异步或有副作用的动作、助手调用和外部工具调用，均建立一条唯一 [WORK] 记录；普通简单查询可省略。最小字段：

```text
[WORK] id=<id> mode=<simple|complex> basis=<硬触发或七维评分> owner=<负责人> role=<岗位>
authorization=<授权来源> scope=<读写范围> forbidden=<禁止范围> lock=<资源锁>
route=<拟用类型> request=<请求> runtime=<真实返回> attempt=<次数> state=<状态>
evidence=<证据> result=<结果> tests=<测试> artifacts=<产物> next=<下一步>
```

状态仅用 PENDING、RUNNING、SUCCEEDED、FAILED、NOT_EXECUTED、UNKNOWN。平时向用户展示简表，失败、偏离和最终交付展开证据；只有没有 PENDING、RUNNING、UNKNOWN 且每项有成功证据时才能写“已完成”。超时/断线先标 UNKNOWN，只做一次有界状态核对，仍不明就暂停交接；无新证据不重试，同一目标最多三轮真正不同的尝试。

simple 必须无硬触发、七维评分最多 1、目标和根因清楚、只涉及一个职责区域且在当前工作区、一条验证路径足够、没有独立并行工作。七维为需求/根因不确定性、改动范围、系统耦合、可逆性与风险、验证/回滚难度、业务/运行影响、协作/并行价值；每维只记 0 或 1，累计 2 即 complex。硬触发完整包括工作区外程序/二进制/外部应用/跨进程；根因未知的截图、日志或复现；公开接口、数据格式、迁移、认证、权限、安全、隐私、付款、合规或不可逆外部操作；构建、发布、生产故障、基础设施、网络、文件系统、并发、异步、性能或资源泄漏；重构、跨模块集成、代码评审、热修、复杂开发；两个以上独立工作包或已知协作风险。代码结构、配置/日志、复现/测量、契约/测试等按不同实质目的计数；完成三项后重评，下一次写入前无法证明简单就升级，第四项直接 complex。

复杂任务只要有安全工作包，首次写入前必须正式派至少一个 luna_max_worker，即使单包或无并行收益；用户明确不派助手才允许当次 direct，并在记录中写明覆盖原因。路由严格为 Luna Max；仅明确 max 不支持才 Luna xhigh（luna_xhigh_worker）；仅专用 Luna 整体明确拒绝或运行时明确未采用才 Terra xhigh；全部不可用或平台无正式入口时由当前主负责人接手，记录 sol_takeover 和实际模型，不能冒充 Sol。普通失败、UNKNOWN、缺模型/档位字段、参数冲突、构建/测试失败或通用 worker 拒绝均不触发回退；缺字段写“无法验证但可继续”。

派工包须脱敏、自包含，列出岗位/agent_type、目标、已证实事实及出处、未知项、决定及理由、授权、读写/禁止范围、依赖、产物、验收、停止条件和 package_id/版本；默认 fork_turns=none。有效写入权限是用户授权、authorization 与 write_scope 的交集并排除 forbidden。同一岗位、职责、授权、范围、依赖和资源锁均未变且实例可追踪时优先复用 followup_task，否则新建；请求、返回、真实模型/档位、任务形态、角色、能力检测和状态均如实记录。Luna 证据分三层：A 请求意图，B 平台返回的真子助手身份，C 运行时模型/档位；角色 TOML、文件存在或界面名称不能替代 B/C。

写入范围、共享接口、数据结构、迁移、配置、端口或构建产物有影响时串行且互斥写入，资源锁记录文件、端口、浏览器会话、账号或产物；范围冻结后再分配独立验收。验收优先另一 Luna，其次符合路由的 Terra；全部助手不可用时由主负责人自验并标“验收例外/非独立验收”。主负责人可在执行者停止写入后做不改变功能、接口、数据、控制流或方案的最小收尾；接手时可在授权范围完整施工。

## 11. 项目根 canonical AGENTS.md

本项目不在指南中复制第二份规则模板。唯一 canonical 规则文件是项目根 `AGENTS.md`，版本必须为 2026-08-03.1；指南只记录来源、生成规则、哈希和验收方法。任何需要更新规则的变更先修改根文件，再机械重生成 Appendix A，并用 validator 检查 source_sha256、版本、稳定锚点和 UTF-8 无 BOM/LF。

根文件导入当前全局规则的来源为 `C:\Users\ma dao\.codex\AGENTS.md`（只读核对，迁移前 SHA-256 由审计记录保存）。来源文件、桌面配置、认证、会话数据库、技能和插件不属于本项目写入目标；规则文件存在不等于运行时已经加载。

项目级 override 按根规则 G1 处理；不得在指南或配置中隐式提高权限、创建永久助手、复制密钥或覆盖 `config.toml`。
## 12. 迁移执行顺序

1. 建立用户需求确认和唯一 [WORK] 记录，冻结 read_scope、write_scope、forbidden、资源锁和验收标准；复杂任务按路由要求派工，用户明确不派助手时记录当次 direct 覆盖。
2. 只读记录 PowerShell、规则发现、override、目标文件和 config.toml 哈希；结构化解析配置并核对 multi_agent_v2 与 model_catalog_json 依赖。
3. 在本地私有目录同步备份目标文件；关闭继承、核对 ACL，保存备份哈希和 config.toml 写前哈希。目标文件哈希若已漂移，停止并交回负责人。
4. 用 apply_patch 写入项目根 `AGENTS.md`、`trusted-codex.toml` 和本指南；不得修改全局 `AGENTS.md`、`config.toml`、模型目录、角色 TOML、技能、旧会话或凭据，除非另有明确授权。
5. 立即做 UTF-8/BOM/LF、大小、Markdown 围栏、模板逐行、版本和术语检查；重新计算目标文件哈希并确认 config.toml 哈希未变化。
6. 由用户手动重启桌面端，新建无敏感、可丢弃任务；分别验收规则加载、工具暴露、真实助手路由和独立验收。运行时模型/档位字段缺失写“无法验证但可继续”，不据此回退。
7. 最终交付展开 [WORK] 的证据、测试、备份位置、哈希、差异摘要、未完成项和下一步；仍有 PENDING、RUNNING 或 UNKNOWN 时不能写“已完成”。

## 13. 验收与失败处理

静态验收至少包括：

- 两份目标文件版本均为 2026-08-03.1；本机 AGENTS.md 小于 32768 字节并保留充足余量，目标值不超过 24000 字节；编码为 UTF-8 无 BOM、换行为 LF。
- 指南所有 Markdown 围栏成对闭合；不内嵌第二份规则模板，Appendix A 的 source_sha256/版本/锚点逐项匹配项目根 `AGENTS.md`。
- Headroom 门槛统一为约 1200 token；未授权旧标签、旧标准示例和会误导路由的措辞不残留。
- 指南包含 PowerShell 7 细节、Headroom 独立 MCP 与回退边界、CodeGraph 脚本、插件恢复脚本、QuickDesk 操作、结构化 config.toml/model_catalog_json 核验、multi_agent_v2 精确配置、备份/ACL/哈希/回滚和唯一 [WORK] 标准。
- config.toml 写前与写后 SHA-256 相同；备份文件哈希与清单相同；目标文件写后哈希已记录。任何哈希漂移、ACL 失败、围栏不平衡、模板差异或敏感值误入输出都标为失败并停止。

动态验收只在新任务中进行，按规则加载、工具暴露、助手身份和运行时模型/档位分层记录，不把其中一层当作另一层成功。助手调用超时先保留 UNKNOWN 并做一次有限状态核对；仍无法确认立即交接，不为了凑尝试次数重复外部动作。回滚必须满足备份和当前哈希双重条件，失败或状态未知时保留现场并请用户决定。

## 14. 最终报告格式

```text
[STATUS] 已完成 / 部分完成 / 被阻碍
[ARTIFACTS] 目标文件、备份目录和非敏感产物
[WORK] id=... state=... evidence=... result=... tests=... next=...
备份哈希、写后哈希、config.toml 未改哈希、版本/编码/模板检查和任何失败原因
```

不要在报告中打印端点、账号、令牌、密码、密钥、完整会话或未经授权的外部状态。

## 15. 六项调度改进的执行契约

本节把根规则 G8 转成迁移后的静态与运行时门禁；它不授权修改外部目标。

### 15.1 正交分类

每个 package 分别声明且只能声明一个 `work_type`（read/write/validate/operate）、一个 `risk`（R0/R1/R2）和一个 WORK `state`（PENDING/RUNNING/SUCCEEDED/FAILED/NOT_EXECUTED/UNKNOWN）。计划层还必须独立记录 `complexity`（simple/complex）、`requested_outcome`（answer/plan/implementation）和 `route`（direct/delegated/sol_takeover）；缺失或冲突字段只读并记 UNKNOWN，不得把角色、风险、状态、复杂度、结果或路由混为单一标签。

### 15.2 唯一集成包

一个 task 只允许一条 WORK 总账和一个 `integration_package_id`。子包、依赖、锁、候选 manifest、修复包、测试和最终验收均须引用该 ID；未绑定产物不得进入交付，写入范围有交集时串行。

### 15.3 动态容量

就绪任务先过滤状态、依赖、锁和 eligible，再按 `min(runtime_headroom, policy_ceiling - active_packages, eligible_ready_count)` 计算容量，其中 `policy_ceiling=8`。runtime headroom 未提供或无法验证时容量为 0 并保留 UNKNOWN；不得使用固定 worker 数或历史上限静默派工。

### 15.4 candidate 绑定

deploy 前必须声明且只能声明一个 `candidate_kind`（simple/complex/build），生成版本化 Candidate Manifest（version=1、algorithm=sha256、按相对路径排序 entries、manifest_hash），并将 `candidate_id`、`candidate_kind`、`integration_package_id` 与 `manifest_hash` 写入集成包/部署计划。候选缺失、大小或哈希漂移即为 drift，阻止 apply；candidate 仍必须脱敏且只来源于项目内产物，绝对部署 target 只能由用户明确授权。

### 15.5 correction packet

修复只能通过 packet_version=1 correction packet，failure_class 仅允许 implementation_defect/verification_defect/scope_gap/environment_blocker/transport_unknown，必填 observed/expected/evidence/correction/authorization/write_scope/forbidden/verification/rollback；packet 含 secret-like 值或字段不全时停止。相同失败最多三轮有新证据的修正；scope_gap 必须停止原 package、升级 package/version 并重新冻结授权与锁，transport_unknown 先核对原请求和外部状态。

### 15.6 validator/deploy 门禁

写入收口后先执行 `python -m trusted_codex validate --root .`；退出码 0 才能进入 deploy。deploy 默认 dry-run，apply 仅允许 candidate 已绑定、validator=0 且目标在 `.local`，或目标是用户明确授权的绝对路径；配置必须同时表达 `allow_authorized_absolute_targets=true` 与 `forbid_unauthorized_external_targets=true`，绝对 target 不改变 candidate 只来源于项目内产物的约束。apply 执行原子写入与失败回滚。文件规则/迁移部署可使用 `validate --static-only` 作为合法静态 gate：即使 `runtime-evidence` 为 UNKNOWN，也可在授权、candidate 和文件校验均满足时执行文件 apply；receipt 必须标记 `static_only=true`、`runtime=UNKNOWN`。该 gate 不证明桌面端、子代理、provider 或 MCP 运行时能力；真实探针仍须显式执行 `--runtime-probe`。runtime-probe 只能读取正式 evidence，不得创建代理或改动全局配置。

### 15.7 迁移后最小验收

静态验收检查根规则版本、trusted-codex.toml TOML 结构、指南围栏、Appendix A 哈希/版本、候选 manifest、敏感信息和 LF/无 BOM；`validate --static-only` 的 receipt 必须包含 `static_only=true` 且 `runtime=UNKNOWN`。动态验收必须在用户手动重启后新建可丢弃任务完成，不能把文件存在、静态 gate 或 CLI 名称当运行时能力证据；真实能力验收须显式执行 `--runtime-probe`。

## 附录 A：由项目根 AGENTS.md 机械生成/验证

<!-- APPENDIX_A_GENERATED:BEGIN -->
version = "2026-08-03.1"
source = "AGENTS.md"
source_sha256 = "F054A767147AE25E2D4C26C25585C4E2EE979263A97547F9685C0E2A01B9FCD5"
source_bytes = 27351
generator = "trusted-codex mechanical appendix v1"
stable_anchors = ["G1", "G2", "G3", "G4", "G5", "G6", "G7", "G8"]
work_types = ["read", "write", "validate", "operate"]
risk_levels = ["R0", "R1", "R2"]
complexities = ["simple", "complex"]
requested_outcomes = ["answer", "plan", "implementation"]
routes = ["direct", "delegated", "sol_takeover"]
work_states = ["PENDING", "RUNNING", "SUCCEEDED", "FAILED", "NOT_EXECUTED", "UNKNOWN"]
candidate_kinds = ["simple", "complex", "build"]
failure_classes = ["implementation_defect", "verification_defect", "scope_gap", "environment_blocker", "transport_unknown"]
policy_ceiling = 8
capacity_formula = "min(runtime_headroom, policy_ceiling - active_packages, eligible_ready_count)"
validator_exit_codes = { pass = 0, drift = 1, untrusted = 2 }
<!-- APPENDIX_A_GENERATED:END -->

生成/验证算法：读取项目根 `AGENTS.md` 的原始 UTF-8 字节，拒绝 BOM、CRLF 或非法 UTF-8；计算 SHA-256 与 `source_sha256` 比较；从稳定标题 G1–G8 和 fenced code 块提取枚举、容量公式、失败类与门禁值；按上面固定字段顺序重新生成标记块并逐字节比较。任一哈希、版本、锚点、枚举、公式、围栏或编码不一致即报告 `drift`，只能重新生成附录，禁止手工修补。

Appendix A 的哈希仅证明静态规则摘要与根文件一致，不证明桌面端已加载规则、运行时已创建助手或部署已执行；动态能力仍须按第 13 节和第 15.7 节在新任务中分层验收。
