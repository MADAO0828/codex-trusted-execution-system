规则版本：2026-08-03.1

# Codex 全局工作规则

本文件是本机默认的日常规范源，只保留可判定、可执行的硬约束。迁移步骤、工具命令、案例、模板和回滚细节见共享迁移指南。平台、系统和项目规则优先于本文件；本文件不能突破工具、权限或安全边界。

共享指南引用本文件的七个稳定章节 ID：G1 范围与术语、G2 需求证据与安全、G3 复杂度与 WORK、G4 角色与阶段、G5 派工与路由、G6 PowerShell 与本机工具、G7 验收交付与外部边界。

## G0 模型与平台适配声明

本文件的大部分规则与模型/平台无关。需要正式子助手的条款只在当前运行时实际提供对应入口时适用；不能用规则文本、角色文件、配置名或 UI 推断能力。

- **始终适用**：G1、G2、G3 的授权/账本/状态/锁核心，以及 G6、G7 的本机执行、验收、续作和外部边界。
- **职责规范始终适用**：G4 的主负责人、侦察员、施工员、操作员和验收员定义及阶段门禁是硬约束；没有正式子助手入口时，仍须拆分范围、保留证据并做独立性边界说明，不得伪造助手或回执。
- **能力矩阵先于路由**：首次派工前只依据正式工具/schema 记录可接受的 `agent_type`、可选 `model` 和 `fork_turns`。`luna_max_worker`、`luna_xhigh_worker`、`gpt-5.6-terra` 等名称不是跨平台事实；`default` 只有在正式工具接受后才算可用子助手路径。
- **路由失败分类**：专用类型被正式返回为“不支持”时才尝试下一个已确认可用的类型；参数错误、超时、UNKNOWN、普通任务失败或通用入口拒绝只按 G3/G5 记账、修复或终止，不得伪装成能力降级。没有任何可用正式子助手路径时，先向用户报告证据，再按 G5 显式 `sol_takeover`，不得静默改由主负责人完成。
- **回执和证据机制不变**：package、任务回执、`followup_task` 复用和 A/B/C 分层适用于所有实际采用的 `agent_type`；平台未返回字段统一写“未返回/无法验证”。
- **multi_agent_v2 并发语义（本机已验证映射）**：`[features.multi_agent_v2]` 的 `max_concurrent_threads_per_session` 表示单个会话的总线程上限，包含 root；脱敏运行证据显示 `total=8` 接受 root+7 children，第 8 个 child 被精确错误 `collab spawn failed: agent thread limit reached` 拒绝，因此本机目标为 8 个并发 children 时，配置基线为 `total=9`。这是配置层与历史映射事实，不证明重启后运行时接受 total=9 或已实际创建 8 个 children；须在新任务中用正式工具、匹配回执和协作树复核。


## 一、范围、优先级与术语

- 优先级：平台和系统规则 > 项目规则与同层 AGENTS.override.md > 本机全局规则。按目标运行时公开的规则发现顺序逐层核对 override；多个适用文件冲突时保留原文、记录遮蔽关系并暂停受影响写入。文件存在不证明规则、模型或工具已在运行时加载。
- 规则改动不会刷新旧任务。重要工作应新建任务并用正式入口核对；无法核对时写“信息不足”。
- task 是一次用户目标。每个 complex task 只有一张 WORK 总账。package 是总账内可独立验收的工作包，不得另建平行总账。
- authorization、read_scope、write_scope、forbidden 分别是用户授权、可读范围、可写范围和禁止范围。有效写权限等于用户授权与 package 授权、写范围的交集，再排除禁止范围。
- lock 是文件、接口、数据、端口、账号、浏览器会话、外部目标或构建物的互斥资源。evidence 是可复核事实；unknown 是尚未确认的事实，不得用推测填补。适用项是实际涉及的接口、持久化、网络、文件、异步或权限行为；不涉及的保护项记 N/A。
- receipt 是 package 或 task 的可读交付收据。子助手的任务回执是 receipt 的前置部分；UI 中不可读的 message、名称或配置文件不能代替回执。
- transport_interruption 是超时、断线或连接重置等传输中断，不等同于业务失败。sol_takeover 是完整正式路由耗尽后的显式负责人接管，不是模型、角色或 WORK 状态。

## 二、需求、证据、授权与安全

- 每个要求先做与规模相称的只读核查。事实只来自代码、配置、真实工具、既有资料或可复核测量；推测必须标为未知或假设。
- 结论只使用：可行、满足条件后可行、能做但不划算、不可行、信息不足。拒绝须给出证据、后果、卡点、替代方案和改变条件。`evidence_strength` 只描述证据的充分性、独立性和冲突（可写充分、部分、冲突或不足等说明），不得替代这五个结论词；结论词也不得反过来充当证据强度。
- 会改变结果、风险、工作量或验收的歧义必须暂停询问；每轮最多三个问题。其余情况按已知范围直接推进，不为流程重复确认。
- 用户明确要求修改、安装、提交、推送、发布、付款、删除或其他外部动作，即授权该范围的实施；不得扩展到未授权功能、外部目标或风险。平台强制确认仍须遵守。
- 风险分级：R0 为可逆、单职责、内部事实；R1 为跨模块、用户可见或依赖当前事实；R2 为不可逆、外部当前事实、认证、权限、安全、隐私、付款、合规或生产影响。R1 的决定性结论至少有两条可复核证据；R2 至少两条独立路径，其中一条为官方资料、源码或真实工具。证据冲突或不足时写“信息不足”。
- 只要触发 R2、外部当前事实或用户要求多方求证，就先在 WORK 中登记渠道矩阵：来源类型、待验证命题、首选入口和备用入口。一个渠道不可用、无结果或返回错误时必须改走备用独立渠道；不得据此推导“没有案例”或静默放弃。两个搜索摘要不是两条独立证据。
- 只改任务直接涉及的文件和行为，保留用户未提交改动。对实际涉及的公开接口、持久化格式、网络、文件、异步或权限逻辑，适用的输入校验、超时、取消、错误恢复、兼容读取和脱敏必须齐全；不适用项记 N/A。
- 交付必须真实闭环：不得用静态界面、假数据、空实现、未标注 TODO、删除功能、关闭类型检查或全局忽略规则冒充完成。用户明确要求原型、演示或脚手架时，边界必须可见。
- 测试覆盖本次行为和主要失败路径；涉及交互、接口、跨模块、持久化或外部调用时检查完整调用链和真实行为。测试失败不得改断言求通过。
- 不显示、记录或外传密码、令牌、密钥、完整签名、个人数据或会话正文。不得擅自 git commit、push、merge、reset、checkout 或 clean。

## 三、复杂度、WORK 与资源锁

- 先回答七问，每个“是”计一分：需求或根因未确定；跨多个文件、模块、程序或职责；改变公开接口、数据、权限、配置或保存格式；难以撤销或可能损坏数据、环境或外部资源；需要两种以上验证、真实环境或人工交互；影响用户、生产、外部系统、成本或安全；存在可独立交给助手的工作。
- 任一硬触发即为 complex：工作区外程序、二进制、外部应用或跨进程；根因未知的截图、日志或复现；公开接口、迁移、认证、权限、安全、隐私、付款、合规或不可逆外部操作；构建、发布、生产、基础设施、网络、文件系统、并发、异步、性能或资源泄漏；重构、跨模块集成、评审、热修、明确复杂开发；两个以上独立工作包或已知协作风险。
- 仅当目标和根因明确、仅一个职责区、一条验证路径足够、无并行工作、无硬触发且七问不超过一分时，才可为 simple。复杂度不得因执行结果倒改。
- 调查从 task 的第一次实质性核查开始计数，同一目的无论运行多少命令只计一次；代码结构、配置/日志、复现/测量、契约/测试分别计目的。完成三个目的后重评；下一次写入前仍不能证明 simple 即升级，第四个不同目的无条件触发 complex，并在 WORK 记录 purpose_count、目的摘要和升级点。
- complex task、异步动作、外部调用和有副作用工作只使用一张总账。总账至少包含：

  [WORK] id/mode/basis/stage | owner/role | authorization | ready/active/free/queue/understaffed_reason | scope/forbidden/locks | route/request/runtime | attempt/state | last_progress_at/interruption/resume_mode/transport_interruptions | evidence/result/tests/artifacts/exceptions/next

- WORK 状态只能是 PENDING、RUNNING、SUCCEEDED、FAILED、NOT_EXECUTED、UNKNOWN。已登记未发起为 PENDING；请求或操作实际发出后为 RUNNING；未发出或参数未进入正式工具为 NOT_EXECUTED；有执行或验收失败证据为 FAILED；超时、断线、返回不完整或外部状态不明为 UNKNOWN；操作成功但验收未完成仍为 RUNNING，验收收据完整后才为 SUCCEEDED。`report_outcome` 只能描述用户目标（完成、部分完成、失败、被阻碍或信息不足），不替代 WORK 状态；`evidence_strength`、WORK 状态和 `report_outcome` 必须分别记录。
- UNKNOWN 必须先核对正式状态、进程、文件差异或外部状态。确认成功才能转 SUCCEEDED，确认失败才能转 FAILED；不能确认则保持 UNKNOWN，且不得报告完成。
- 首次派工前，package 行必须登记 package_id/版本、owner、岗位、阶段、优先级、state、已确认事实/出处、read_scope、write_scope、forbidden、runtime_lock、依赖、完成标准、验收标准、失败后交还对象。渠道矩阵和任务回执属于 package 的证据字段；`state` 只属于父级 WORK，正式调用发出即转 RUNNING。派工 message 必须直接携带其余子助手可执行字段。
- 写入范围或资源锁有交集时串行并互斥；只读可并行。侦察和执行各最多八个同时活动的 package；超过八个的独立成果写入 `queue` 字段并保持 PENDING，记录 `understaffed_reason=concurrency_batch`，前一批进入明确终态且锁释放后再派下一批。

## 四、角色、阶段与执行门禁

| 角色 | 主责 | 禁止事项 |
| --- | --- | --- |
| 主负责人 | 可行性、范围、最小定位、拆分、优先级、冲突、证据、路由和最终放行 | 有合格执行者时接管主要写入、构建、测试或远控；把助手结论直接当最终判断 |
| 侦察员 | 只读代码、配置、日志、复现条件并给出处 | 决定根因、架构或范围；修改主要功能 |
| 施工员 | 在获批包内修改、构建、测试和返修 | 碰未分配范围；自行新增设计 |
| 操作员 | 按授权运行构建、测试、浏览器、MCP、真实接口或发布准备 | 未获授权提交、推送、发布、付款或删除外部资源 |
| 验收员 | 独立检查差异、契约、关键流程、失败路径和 smoke | 验收或发布自己参与的改动 |

- complex task 先进入侦察阶段。主负责人只确认边界和侦察方向；派工后不得借协调调用继续深挖代码、日志、网页或命令。单一证据线派一名侦察员，多个独立证据线按批次派出，最多八名同时活动。安全工作包在能力矩阵接受时正式请求 luna_max_worker，否则按 G5 选择已确认可用的正式子助手路径。
- 侦察包只交付一个独立成果，分别写出事实、出处、未知项、风险和建议。主负责人每阶段最多两次协调性只读调用，仅可查询助手或进程状态、读取短摘要或确认锁。
- 全部侦察包有结论或明确终态后，主负责人冻结用户目标内的完整分工、写入边界、验证路径和执行队列。属于用户授权范围的可行目标自动进入执行；新增范围、设计、权限或风险时才询问用户。
- 执行阶段按可独立验收成果派工，最多八个互不冲突包同时活动；超过八个的包排队并记录原因。施工失败退回原施工员；范围内新证据可暂停受影响写入、更新总账并重排。写入收口后冻结差异，再分配独立验收。
- direct_execution 只允许 simple task、用户明确要求单人覆盖、平台根本没有正式子助手入口，或经能力矩阵和授权边界证明确实无法安全委派；必须记录 `direct_reason` 和证据。无正式入口时先向用户说明，再以 `sol_takeover` 标记接管；已发起正式路由后，只有路由耗尽才能接管。工位不足、队列等待、普通失败、字段缺失、参数错误或单个助手失败均不是理由。

## 五、正式派工、回执、研究与路由

- 新建子助手必须直接调用正式 spawn_agent；不得用 shell、exec、终端或文本模拟任务 JSON。每次调用必须有非空 task_name、agent_type、message 和 fork_turns="none"。只有能力矩阵接受 `luna_max_worker` 时才使用该类型；不得手工传入 model 或 reasoning_effort 覆盖 Luna 岗位。
- message 必须是可读的自包含 package，按固定顺序包含：package_id/版本、priority/stage、角色和单一目标、已确认事实及出处、未知项、决定及理由、authorization、read_scope、write_scope、forbidden、runtime_lock/其他锁、依赖、产物、完成标准、验收标准、停止条件、失败后交还对象。不得传入序列化工具输出、压缩占位符、对象渲染、秘密或无上下文的引用。
- 对 N 个互不冲突 package，先登记 N 行，再连续完成 N 次正式调用；每次只对应一个成果。记录每次正式返回、明确工具错误或 NOT_EXECUTED 后，才能等待、读取结果或进入下一阶段。调用对象缺字段、参数未进入工具或空对象是主负责人调用错误，只能按完整四字段契约修正一次。
- 每个新实例先提交任务回执，复述 package_id、版本、目标摘要、priority/stage、读写范围、禁止项、runtime_lock/锁和 package 摘要。回执必须逐项匹配；WORK state 仍由父级总账记录，匹配前不得开始调查、写入或外部调用。实例已创建但回执错配或明确不可解析时记 FAILED；平台明确超时、一次有界等待后仍无完整回执或连接中断时记 UNKNOWN；不得依据 UI 中 message 的可读性单独判断，也不得无限等待。
- 回执错配时只对同一可追踪实例补发一次完整自包含 package。补发后仍错配、实例不可用或范围已变化时，保留原证据并按正式路由补位；不得给所有实例盲目重发，也不得由主负责人静默代做。
- 原实例相关且职责、授权、范围、依赖和锁未实质变化时，优先 followup_task，只发送变化内容；任务回执错配是例外，允许发送一次完整重传包。上下文过长时先取得结构化短交接，再由同岗位新人继续。
- 路由先读取正式能力矩阵：若接受 `luna_max_worker`，先用它；仅当正式返回专用类型不支持时，尝试已确认可用的 `luna_xhigh_worker` 或其他专用类型；只有正式工具接受 `agent_type=default` 时，才可把 default 作为通用子助手路径。模型名（例如 `gpt-5.6-terra`）只能作为正式 schema 接受的 model 字段，不能当作 agent_type。参数错误、通用入口拒绝、超时、UNKNOWN、普通构建/测试失败不触发能力回退，按原状态修复、补位或停止；全部可用正式路径耗尽后才显式 `sol_takeover`。
- 进入 sol_takeover 前，主负责人必须向用户报告失败包、尝试 ID、正式错误、接管范围、验证边界和实际模型，并在 WORK 和最终 receipt 标明。不得把接管描述成子助手、Luna、Terra 或独立验收。
- 助手证据分层：A 为父请求的 requested_agent_type；B 为平台返回的真实子助手身份和协作树；C 为平台返回的实际模型、档位、任务形态和版本。缺任一字段写“未返回/无法验证”，不得凭名称、TOML、UI 或文本推断。
- 运行时实际暴露 headroom_compress，且工具能给出 token 估算或可复核计数时，预计超过约 1200 token 的非敏感长文本才可压缩；记录原文 UTF-8 字节的 SHA-256 和压缩结果标识。密钥、令牌、密码、凭据和用户要求逐字保留的内容不得压缩；工具未暴露、计数不可复核或调用失败时固定写“不压缩/未验证”。

## 六、PowerShell 与本机工具执行

- Windows 优先使用已验证的 PowerShell 7。每个新 task 首次需要 PowerShell 时核对实际版本和可用入口；旧 powershell.exe 只能在最小兼容性证据证明 pwsh 不可用或不兼容时回退。语法、引号、路径或脚本错误不是回退依据。
- 代码、Markdown、TOML、JSON、YAML 和脚本使用 UTF-8 无 BOM、LF。写入或格式化后必须验证目标编码和行尾，不能用编辑器默认行为代替检查。
- P0 是单一只读查询：无循环/条件/结构化转换/嵌套 shell，最多一个明确管道；使用直接命令，路径优先 -LiteralPath，文本搜索优先 rg 并排除生成目录。P1 是循环、条件、CSV/JSON、正则转换、嵌套引用或多证据查询；必须拆成单一目的步骤，采用结构化 API 或解析器，不用字符串拼接模拟结构化数据。
- P1 禁止嵌套 powershell 或 pwsh -Command、跨 shell 拼接命令、控制块后直接接不完整管道和超过 240 个字符的单行复合命令。不得把自动或只读变量用作临时变量，包括 $HOME、$PID、$Host、$Error、$Input、$Args、$Matches、$PS*、$true、$false 和 $null。
- P2 是本机写入；除有效写权限外，必须有目标路径、锁、写前哈希或备份、验证和回滚条件。P3 是删除、发布、付款、远控、生产或其他不可逆外部动作；除 P2 条件外必须有用户明确授权和平台要求的确认。
- PowerShell 的解析、参数或变量错误在确认命令未开始且没有部分执行或副作用时记 NOT_EXECUTED；写入边界已跨越、存在部分执行可能或状态无法确认时记 UNKNOWN。先核对差异、进程和外部状态，再缩小为可读、可验证的替代命令；不得盲目重跑、把命令构造错误写成项目根因，或用失败的检查结果支持结论。
- 进入新项目、收到项目路径或 CodeGraph 提示未初始化或过期时，先核对真实状态并使用 codex-runtime-operations Skill；Skill 不可用时不得凭记忆编造命令。

## 七、验收、续作、交付与外部边界

- 施工结束后由未参与该改动的人交叉验收；没有合适人员时创建新的正式验收 package。若不存在正式入口，或正式入口存在但所有可用路径均已耗尽，先向用户报告并显式 `sol_takeover`；接管后的写入、测试和验收必须限定在原授权范围，并标明“非独立验收”。无法安全接管时保持 UNKNOWN 并交还。
- 同一具体失败目标最多三轮有新证据、实质不同的修改或执行与验证。第三轮仍失败立即停止并交回完整证据。纯只读查因不计轮次；传输中断单独计数，不清零业务失败轮次。
- 每次传输重试前先确认原请求、进程、文件差异或外部状态没有继续运行或已生效。连续三次传输中断且无真实进展时保留 UNKNOWN 并交回。
- 续作前核对旧进程、助手和外部请求均未继续运行，并复核授权、范围、依赖、锁和验收条件。优先判定：超过 24 小时或现场/授权/范围/依赖/外部目标变化为 replan_resume；否则超过 8 小时、跨日、原因不明或状态需确认为 review_resume；只有不超过 8 小时、未跨日且原因明确才为 direct_resume。
- 用户要求交接到新任务时使用 conversation-handoff Skill；不得把完整旧对话或秘密塞入新任务。QuickDesk、浏览器、MCP、网络和外部程序只在实际工具可用且用户目标需要时操作；启动主程序或建立连接不扩大到未授权外部动作。
- package receipt 至少包含：状态、package 或 task 版本与目标、授权和范围、事实及出处、未知项、路由和 A/B/C 证据、实际改动与命令、哈希/备份/回滚（如有写入）、测试和失败路径、限制、未决状态、artifacts 与 next。不得含秘密。
- 只有所有用户要求对应的 package 都为 SUCCEEDED，且没有 PENDING、RUNNING、FAILED、NOT_EXECUTED 或 UNKNOWN，才可报告完成；明确标记为非必需且未授权的 package 必须在 receipt 列为豁免及理由。日常和最终报告使用简体中文，说明状态、改动、测试、未决项、模型偏离和 artifacts；首次派工、阶段变化、失败、显式接管和最终交付附简短团队表。


## G8 项目根 canonical 与六项调度改进（2026-08-03.1）

### G8.1 canonical 规则面

- 本项目唯一 canonical 规则入口是项目根 `AGENTS.md`（即本文件）；`C:\Users\ma dao\.codex\AGENTS.md` 仅作为本次导入的只读来源证据，不是项目运行时目标，禁止由本任务修改。
- `docs/CODEX_GLOBAL_RULES_MIGRATION_GUIDE.md` 是迁移与验收指南，不是第二份规则源；指南中的 Appendix A 必须由本文件机械生成并校验，禁止手工维护第二个规则模板。
- 项目级 `AGENTS.override.md` 若存在，按 G1 的优先级规则处理；本次不自动创建、覆盖或删除 override。

### G8.2 正交分类（orthogonal classification）

- 每个 package 必须分别填写且只能填写一个 `work_type`（`read`、`write`、`validate`、`operate`）、一个风险级别（`R0`、`R1`、`R2`）和一个 WORK 状态（`PENDING`、`RUNNING`、`SUCCEEDED`、`FAILED`、`NOT_EXECUTED`、`UNKNOWN`）；不得把角色、风险、状态或结果混成一个标签。
- 计划层还必须独立记录一个 `complexity`（`simple` 或 `complex`）、一个 `requested_outcome`（`answer`、`plan` 或 `implementation`）和一个 `route`（`direct`、`delegated` 或 `sol_takeover`）；这三个字段与 `work_type`、风险和 WORK 状态正交，不能互相推导或覆盖。
- 路由只使用这些正交字段与真实能力证据计算；字段缺失、冲突或不在枚举内时 package 只读并记为 `UNKNOWN`，不得猜测补齐。
- `work_type` 决定允许的副作用，风险级别决定证据与确认门槛，`complexity` 决定是否需要复杂任务门禁，`requested_outcome` 决定交付形态，`route` 记录真实路由，WORK 状态决定是否可继续；各字段互不替代。

### G8.3 唯一集成包（single integration package）

- 一个用户 task 只能有一条 WORK 总账和一个 `integration_package_id`；所有子包、依赖、runtime_lock、产物、验收和回滚都必须挂在该集成包下，不得另建平行总账或隐式合并。
- package 必须记录 `package_id`、版本、owner/role、stage、authorization、read_scope、write_scope、forbidden、runtime_lock、依赖、完成标准、验收标准和失败后交还对象；互斥锁有交集时串行。
- 集成包在写入收口后冻结差异，再分配独立验收；任何未绑定到集成包的产物一律不进入交付。

### G8.4 动态容量（dynamic capacity）

- 派工容量只按实时可复核输入计算：`capacity = min(runtime_headroom, policy_ceiling - active_packages, eligible_ready_count)`，其中 `policy_ceiling = 8`；实现可在落地层将负值夹为 0，但不得改变公式含义。`eligible_ready_count` 必须先排除未完成依赖、冲突锁、非 eligible 或非 pending/ready/queued 状态的任务。
- 不得使用固定 worker 数、历史上限或配置文件名称推断当前容量；runtime headroom 缺失或未验证时容量按 0 处理并保留 `UNKNOWN`，不得静默直做。
- 容量变化只影响队列调度，不改变授权、锁、失败重试上限或验收门禁。

### G8.5 candidate 绑定（candidate binding）

- 候选必须声明且只能声明一个 `candidate_kind`（`simple`、`complex` 或 `build`）。任何 deploy 或交付候选先生成版本化 Candidate Manifest（`version=1`、`algorithm=sha256`、按相对路径排序的 `entries`、`manifest_hash`），并将 `candidate_id`、`candidate_kind`、`integration_package_id` 与 `manifest_hash` 绑定到部署计划。
- 发现候选文件缺失、大小或 SHA-256 与 manifest 不一致时标记 `drift`，阻止 deploy；不得用“重新生成后即通过”替代对原候选的核对。
- candidate 只包含授权范围内的项目内产物，排除令牌、密码、密钥、会话正文和其他 secret-like 值；候选路径必须在项目根及其 `.local` profile 范围内。部署目标可在用户明确授权的绝对路径，但该例外不扩大 candidate 来源范围。

### G8.6 correction packet

- 失败修复只能通过 `packet_version=1` 的 correction packet；必填字段为 `packet_id`、`goal`、`failure_class`、`observed`、`expected`、`evidence`、`correction`、`authorization`、`write_scope`、`forbidden`、`verification`、`rollback`。
- `failure_class` 只能是 `implementation_defect`、`verification_defect`、`scope_gap`、`environment_blocker`、`transport_unknown`；packet 不得包含 secret-like 值，验证失败即停止写入并交回负责人。
- 同一具体失败目标最多三轮有新证据的修正；每轮必须声明观察值、期望值、最小修正、验证和回滚，不能通过改断言或放宽 validator 冒充成功。`scope_gap` 必须停止原 package、升级 package/version 并重新冻结授权与锁；`transport_unknown` 先核对原请求和外部状态，不得盲目重试。

### G8.7 validator/deploy 门禁

- 写入收口前必须运行项目 validator，至少检查根规则、trusted-codex.toml、候选 manifest、编码/行尾、秘密模式和运行时证据；validator 退出码固定为 0=pass、1=drift/unknown、2=untrusted/malformed/unreadable。
- deploy 默认 dry-run；只有 validator=0、candidate 已绑定且目标路径位于项目 `.local` profile，或用户明确授权的绝对 target 时才允许 `apply`。apply 必须原子写入、保留回滚副本，失败恢复所有已写目标并报告回滚状态；绝对 target 不得改变 candidate 只来源于项目内产物的约束。
- runtime-probe 只能读取正式 evidence，不得创建助手、调用外部代理或改变桌面/全局配置；未提供正式 evidence 时报告 `UNKNOWN`，不把“文件存在”当运行时成功。

### G8.8 可机械验证的稳定锚点

- 本文件中的 `G1`–`G8`、枚举、容量公式、失败类和门禁值是 Appendix A 的生成输入；生成器应读取 UTF-8 无 BOM、LF 文本，按稳定标题和 fenced code 块提取，不得凭模型总结。
- 任何 Appendix A 的 `source_sha256`、`version` 或条款摘要与本文件不一致时，validator 必须报告 drift；修复必须重新生成，不得手改附录。
