# codex-sol-luna：main 与 v0.3.0 指定提交审计

## 结论

结论为“满足条件后可行”：main commit `67fb0580a15b4bacf072056c1ab36e4e1739d810` 可通过公开 GitHub API 复核；用户给出的 v0.3.0 commit `47b11d3137ddacdde03926a8753fd8226135cf87` 在本机候选仓库、`yehyakin/codex-sol-luna` 公开仓库和 GitHub commit/search API 中均未找到对象，因此不能完成对称的版本差异审计。本文不以相近提交、分支名或 README 中的版本文字替代该 SHA。

## 来源与方法

- 规范仓库：`https://github.com/yehyakin/codex-sol-luna`
- main 提交 API：`https://api.github.com/repos/yehyakin/codex-sol-luna/commits/67fb0580a15b4bacf072056c1ab36e4e1739d810`
- v0.3.0 指定提交 API：同一 endpoint 的 `47b11d3137ddacdde03926a8753fd8226135cf87` 路径返回 “No commit found for SHA”。
- 交叉核验：公开仓库的 `v0.3.0` tag 当前指向 `c0f7fdb10544cb5636016ccd694e6fc17057d389`（提交消息 `docs: finalize v0.3 implementation report`，单文件、195 additions / 132 deletions），不是用户给出的 `47b11d…5cf87`；本文不把 tag 目标冒充为用户指定 SHA。
- 文件内容只读自 GitHub Contents API 的 main commit；未复制源码到本项目。文件字节数与 SHA-256 由 API 返回的 base64 内容计算；同时记录 API 返回的 Git blob SHA-1。
- 审计日期：2026-08-03（Asia/Shanghai）。

## 提交元数据

| 目标 | 可复核元数据 | 状态 |
| --- | --- | --- |
| main `67fb0580…9d810` | merge commit；提交消息为 “Merge README Control Orbit redesign”；作者 `KiN3`；提交时间 `2026-08-03T12:01:24Z`；父提交 `d7029750…10e5` 与 `05d42762…33cf`；16 个文件，278 additions / 639 deletions | 已核验 |
| v0.3.0 `47b11d31…5cf87` | 未返回作者、日期、父提交、文件列表或对象内容 | `UNKNOWN`，待提供可访问仓库/远端或正确 SHA |
| 公开 tag `v0.3.0` → `c0f7fdb1…d389` | 可核验，但不是用户指定 SHA；单文件提交，父提交 `0ed1d9d4…99dd` | 仅作交叉证据，不替代指定 SHA |

## main 变更面审计

从提交 API 的文件清单可见，main 主要集中在四个面：

1. **双语 README 与视觉资源**：`README.md`、`README.en.md`、中英文 hero/control-plane SVG 更新；旧的 `docs/assets/sol-luna-*.svg` 四个文件被移除。
2. **生命周期脚本**：`scripts/install.ps1`、`scripts/validate.ps1`、`scripts/validate.sh` 更新；可见校验逻辑包含 reparse-point/符号链接拒绝、路径链检查、UTF-8 读取、哈希和树摘要、Markdown/SVG 安全校验，以及安装事务回滚路径。
3. **契约测试**：`tests/test_readme.py` 与 `tests/test_installers.py` 更新；README 测试覆盖双语章节、canonical repository URL、图片目标、配色、免责声明、费率/场景表等契约。
4. **发布叙事**：README 将 Direct、Sol-only、Sol → Luna 三条路径、Sol 审查闭环、失败关闭、证据绑定和平台生命周期放在首屏文档中，并明确成本测算是样本与费率快照而非保证。

## 关键文件哈希（main）

下表的 `git_blob_sha1` 是 GitHub Contents API 返回的 blob SHA-1；`sha256` 是同一版本文件原始字节的 SHA-256。哈希用于审计绑定，不代表把源码复制到本项目。

| 文件 | 状态 | 字节数 | git_blob_sha1 | sha256 |
| --- | --- | ---: | --- | --- |
| `README.md` | modified | 16319 | `4b3e414abbdf76cfcdebe8cfec2938e939fcea2d` | `03ae63f0e4aed1880ee1f00b616ac7860963b88d4f5c3e647bef79bef18dee95` |
| `README.en.md` | modified | 17632 | `8d141c27a3ad5825c3066fdaee1427547294fe6b` | `d62efe47bebc0409e76be8d78379e4a72e5719075ab16531c9ec492bccddf8d1` |
| `scripts/validate.ps1` | modified | 14180 | `1ae4d52ccdcea80953f1301e867d2ae5e8d825c6` | `88135b89cb255e59e574b2702fe90aebbb24433dd63306d8b97f950d0115cb58` |
| `tests/test_readme.py` | modified | 35583 | `ed7ac3070c44f49b82f59c5ede808ed7e8f4fec7` | `25323894900d0779e1d85aa132ff238496b342221a163a0258bde43664e0a3d3` |
| `docs/assets/readme/hero-zh.svg` | modified | 5731 | `935638a267ca98c26e7b894e82bdf25b61de783b` | `8ea2a719447dae256581ce445f8d230b1bea3c553c3bee192a86e0380fe66022` |
| `docs/assets/readme/control-plane-zh.svg` | modified | 7175 | `2f569f06bbc76b9b3b8c803cbfd17925dd497c94` | `8d7f342b8507cc034b7aa4e6988ebb7fffb94047e332039f7f09ef56b3ae323a` |

## 优点

- **边界和证据叙事更清楚**：README 把 controller/worker 的职责、write scope、changed paths、验证和最终审查写成可检查闭环，降低“worker 完成即交付”的误读风险。
- **生命周期安全性增强**：PowerShell 路径链、reparse-point、哈希、原子/事务式回滚和备份状态校验，适合安装器这种跨目录写入场景。
- **契约可回归**：README 与安装器的关键承诺由测试锁定，双语页面和本地 SVG 目标也有明确检查，减少文档改版后失配。
- **可读性与本地化改善**：中英文 README 与 Control Orbit 视觉资源成对更新，旧资源清理后引用面更集中。
- **成本口径更诚实**：文档区分 API 美元与 subscription credits，并标明样本、日期、非保证和 Direct 路径 0% 节省，降低营销数字被误用的可能。

## 风险与不足

- **v0.3.0 基线不可验证**：缺少用户指定 SHA 的对象；虽然公开 tag `v0.3.0` 指向另一 SHA `c0f7fdb…`，但这不能证明两者等价。因而仍无法确认 main 相对用户指定基线的真实 diff、文件哈希、回归范围或是否为同一仓库历史；发布前必须补充可访问 remote、bundle 或正确 SHA。
- **merge commit 的审计边界**：main 同时合并两个父提交，16 文件中包含大段删除（639 行）；仅看 merge 摘要不足以替代逐父提交审查，尤其是旧 SVG 删除是否被所有引用迁移需在目标 checkout 运行测试确认。
- **平台声明仍需实机证据**：README 将 Windows 11 与 Server 2022 列为支持目标，同时承认托管 Windows runner 不能证明原生 Windows 11；因此不能把 CI 结果直接当作 Windows 11 验收。
- **成本与费率是时间敏感事实**：README 使用 2026-08-02 快照和样本测算；费率、模型名、credits 口径改变时，必须重新核验官方来源并更新测试/文档。
- **本次未运行远端项目测试**：本工作包只做公开 API/内容审计，没有 checkout 远端、运行其安装器或测试套件；运行态兼容性、权限边界和回滚行为仍需在隔离环境验收。

## 验收建议

1. 提供 v0.3.0 正确可访问的仓库与 SHA，重新执行同一 API、文件清单和哈希流程。
2. 在隔离目录 checkout main，分别运行 POSIX 与 PowerShell validate/installer 测试；另行记录原生 Windows 11 证据，不能用 Windows Server CI 替代。
3. 对 merge 的两个父提交分别做 diff review，确认被删除的旧 SVG 没有残留引用，并把最终 candidate 的 commit+diff identity 绑定到测试收据。
