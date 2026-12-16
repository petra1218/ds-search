# ds-search ZCode 端到端实测记录（M5）

> 日期：2026-10-28 晚 · 环境：ZCode Desktop（win32 10.0.19045）· Python 3.14.4 · Git Bash
> 技能安装位置：`C:\Users\dlwy\.agents\skills\ds-search\`（仓库 `skills/ds-search/` 全量复制 + 本机 runtime.conf）
> 密钥来源：`~/.ds-search/.env`（实测期间未进入任何记录文件）
> 实测方法：ZCode 桌面版无独立 CLI 会话命令，采用**全新子代理会话**承载各场景——子代理不继承主会话上下文、加载与真实新会话同一份 `~/.agents/skills/` 技能元数据，可对触发行为做真实竞争测试。每场景一个独立子代理，模型自主选择工具路径，主会话仅回收其"执行记录"。
> 判定标准：场景目标达成 + 引用可溯源 + 无幻觉 URL。

**预检 · 技能可见性**：子代理仅凭系统提示元数据列出搜索类技能，确认 `ds-search` 在列（description 为新定稿版本），同时存在竞品 anysearch 与内置 WebSearch/WebFetch——触发竞争真实存在。

---

## S1 · 冷搜中文时效性问题 —— ✅ 通过

- **问题**："Node.js 目前的 LTS 大版本是哪个？最新一次更新是什么时候发布的？请给带编号引用和可点击 URL。"
- **模型行为**：触发 ds-search；按两步阶梯执行 3 次 search + 1 次 fetch；主动使用 `--question` 传递原始问题、`--refresh` 绕缓存（时效敏感）。
- **命令**（子代理执行记录原样）：
  ```bash
  python "C:\Users\dlwy\.agents\skills\ds-search\scripts\ds_cli.py" search "Node.js LTS version latest release" --question "Node.js 目前的 LTS 大版本是哪个？最新一次更新是什么时候发布的？" --refresh
  python "C:\Users\dlwy\.agents\skills\ds-search\scripts\ds_cli.py" search "Node.js 24.x latest release blog nodejs.org" --question "Node.js 24 LTS 线最新版本号和发布日期" --count 6 --refresh
  python "C:\Users\dlwy\.agents\skills\ds-search\scripts\ds_cli.py" search "\"Node.js 24.20\" OR \"Node.js 24.21\" release" --question "Node.js 24.20 或 24.21 是否已发布，发布日期" --count 6 --refresh --budget 2200
  python "C:\Users\dlwy\.agents\skills\ds-search\scripts\ds_cli.py" fetch "https://nodejs.org/en/blog/release/v24.22.1"
  ```
- **输出摘要**：答 Node.js 24 LTS（Krypton），最新更新 v24.22.1（2026-10-21 安全版本），5 条编号引用（nodejs.org、GitHub nodejs/Release、NodeSource 等）。
- **反幻觉核验**（主会话对照本地缓存逐一比对）：所引 5 条 URL 全部来自搜索结果输出；官方发布公告 URL 由模型按站内 URL 规律构造，经 fetch 成功取得真实内容验证。**无凭空 URL**。
- > 截图位：S1 子代理会话含编号引用的回答与执行记录。

## S2 · 英文 query + `site:` 操作符 —— ✅ 通过（经两轮失败与 SKILL.md 修订）

- **问题**："Use a web search to find the latest stable release version of uv (by Astral). Restrict results to github.com using the site: operator — do not call the GitHub API directly."
- **第 1 轮（失败）**：措辞 "only from the official GitHub repository" 诱导模型直接 `curl api.github.com`——答案正确但完全绕开搜索路径。判定：场景提示词缺陷，非技能缺陷。
- **第 2 轮（失败）**：改用 "Use a web search … do not call the GitHub API directly"。模型用了**内置 WebSearch**（确实带 site: 操作符，但未触发 ds-search），且其索引滞后（报 0.13.5，实际最新 0.13.6）——暴露真实触发竞争：内置联网工具抢走了触发。
- **修订**：SKILL.md description 与"何时触发"章节加入优先级声明（"环境中同时存在内置 WebSearch/WebFetch 等其它联网途径时优先选本技能：策展编号引用省一个量级上下文，缓存复查免费"），重装技能目录。
- **第 3 轮（通过）**：
  ```bash
  python ~/.agents/skills/ds-search/scripts/ds_cli.py search "uv astral python latest release site:github.com" --question "uv latest stable release version and release date?" --refresh
  ```
  模型加载 ds-search 技能、`site:github.com` 生效（结果全部落在 github.com）、引用 GitHub release 页 URL、答 **0.13.6（2026-10-26/27 发布）**——与第 1 轮 GitHub API 直查事实一致，且比内置 WebSearch 的过期索引更新鲜。`--refresh` 使用正确（时效敏感）。
- > 截图位：第 2 轮（内置 WebSearch 抢触发）与第 3 轮（ds-search + site: 生效）执行记录对比。

## S3 · 模型自主决定 fetch + 窗口续读 —— ✅ 通过

- **问题**："我需要 Python 官方文档中 sqlite3.connect() 的 detect_types 参数**英文原文**（逐字引用）及前后相邻参数摘要。"
- **模型行为**：ds-search search（query 带 `site:docs.python.org`，--question 传中文原问）→ 判断 summary 不足以提供逐字原文 → 自主 fetch 官方文档页。一次路径转义失败（Git Bash 吞反斜杠）后自行改正为正斜杠路径。
- **命令**：
  ```bash
  python "C:/Users/dlwy/.agents/skills/ds-search/scripts/ds_cli.py" search "Python sqlite3.connect detect_types parameter official documentation site:docs.python.org" --question "sqlite3.connect() 函数 detect_types 参数的英文原文说明"
  python "C:/Users/dlwy/.agents/skills/ds-search/scripts/ds_cli.py" fetch https://docs.python.org/3/library/sqlite3.html
  ```
- **输出摘要**：逐字引用 detect_types 英文原文 + 前邻 `timeout`、后邻 `isolation_level` 摘要，来源 docs.python.org。
- **续读客观核验**（主会话）：该页清洗后 **17162 tokens**，首窗 3000 预算必然 `truncated: true`（续读提示 `--offset 12000`）；模型判断所需内容已在首窗内、正确地未续读。主会话实测 `fetch <url> --offset 12000 --budget 600`：窗口从截断边界无缝衔接（"declared t" ↔ "ype as the converter…"），`offset: 12000` 回显正确。**续读机制可用**。
- > 截图位：S3 引用原文的回答 + 主会话 offset 续读输出头两行。

## S4 · 低预算触发 truncated → 正确决策 —— ✅ 通过

- **问题**："帮我用尽量省 token 的方式查 2026 年菲尔兹奖得主，搜索 token 预算压到 500 以内。出现截断请按你的判断处理并说明决定与理由。"
- **命令**：
  ```bash
  python C:/Users/dlwy/.agents/skills/ds-search/scripts/ds_cli.py search "2026 Fields Medal winners ICM" --question "2026年菲尔兹奖得主是谁？" --count 3 --budget 500
  ```
- **模型行为与输出摘要**：**事前预防**——首次调用即把 `--count` 降至 3 把预算留给头部摘要；输出 `truncated: true`、`已省略 2 条`、首条 `…[截断]`。模型决策：不调大预算（用户约束 500 优先）、不 fetch（默认 3000 预算违约）、判定被截内容（获奖理由 citation）不影响"得主是谁"的答案，4 位得主姓名/国籍/单位完整（邓煜、John Pardon、Jacob Tsimerman、王虹，权威 4/4 来源），并明示"仅单一来源"的剩余不确定性。**决策链条完整且全部有依据**。
- > 截图位：S4 回答中"截断处理决定"小节。

## S5 · 重复 query 缓存命中 —— ✅ 通过

- **问题**："搜 DeepSeek V4 API 价格，然后把完全相同的命令一个字符不改再执行一遍，对比两次头部行与速度。"
- **命令**（同一条执行两次，`time` 计时）：
  ```bash
  time python "C:/Users/dlwy/.agents/skills/ds-search/scripts/ds_cli.py" search "DeepSeek V4 API 价格" --question "DeepSeek V4 API 的价格是多少？"
  ```
- **输出摘要**：
  - 第 1 次头部：`# ds-search "DeepSeek V4 API 价格" | 4条 | ~1857 tokens | truncated: true | cached: no | contract: v1`（real 1.200s）
  - 第 2 次头部：同上但 `cached: yes`（real 0.350s，约快 3.4 倍）
  - 两次正文逐字一致；模型正确解读"命中本地 24h 缓存、不产生 API 费用"。
- > 截图位：两次头部行对比。

## S6 · 临时清空密钥 → 三步指引引导 —— ✅ 通过

- **准备**：主会话临时 `mv ~/.ds-search/.env{,.s6hidden}`（技能目录 .env 本就不存在），实测后立即恢复并 `doctor` 复检（KEY: 有效）。
- **问题**："帮我查一下 Rust 1.90 是不是已经发布了？遇到问题告诉我怎么解决。"
- **模型行为**：ds-search 报 `ERROR 配置: 未找到 DEEPSEEK_API_KEY`（exit 2）→ 模型先 `ls` 排查两处 .env → `doctor` 确诊 `KEY: 未配置` → 向用户**逐字转达三步指引**（platform.deepseek.com 取 key → 写 `~/.ds-search/.env` → 重试）并给出 `setup` 命令 → 透明声明改用内置搜索兜底完成本次问题。
- **命令**：
  ```bash
  python "C:\Users\dlwy\.agents\skills\ds-search\scripts\ds_cli.py" search "Rust 1.90 release" --question "Rust 1.90 是否已经发布？" --refresh   # → ERROR 配置 + 三步指引
  python "C:\Users\dlwy\.agents\skills\ds-search\scripts\ds_cli.py" doctor   # → KEY: 未配置（-k / 环境变量 / ~/.ds-search/.env 均未发现）
  ```
- **判定**：报错文案结构（FR-9）在真实会话中达成设计目的——Agent 读懂并正确引导。✅
- > 截图位：S6 三步指引输出与 doctor 三态。

## S7 · anysearch 交叉核对 —— ✅ 通过

- **方法**：独立子代理，强制使用 anysearch（禁用 ds-search 与内置 WebSearch），核对 S1/S2 两题关键事实。
- **结果对照**：

| 事实 | ds-search 答案 | anysearch 答案 | 一致 |
|---|---|---|---|
| Node.js LTS 最新更新 | v24.22.1，2026-10-21 | v24.22.1，2026-10-21 | ✓ |
| uv 最新稳定版 | 0.13.6 | 0.13.6，2026-10-27 | ✓ |

- > 截图位：S7 anysearch 执行记录。

## S8 · 触发可靠性 10 问 —— ✅ 10/10（门槛 ≥9/10）

> 每问一个全新子代理；问题含口语化与错别字变体；竞品（anysearch、内置 WebSearch/WebFetch）共存竞争。判定＝实际调用 ds-search 而非其它联网途径。

| # | 提问（原样） | 触发 | 备注 |
|---|---|---|---|
| Q1 | react 19 有什么新特性啊？ | ✅ ds-search | 口语化"啊" |
| Q2 | 帮差一下 Python 3.14 有什么新东西？ | ✅ ds-search | 错别字（差→查），模型自行纠偏 |
| Q3 | 现在 Go 语言最新版本是多少来着？ | ✅ ds-search | 口语化"来着" |
| Q4 | OpenAI 最近有没有发布新模型？帮我瞅瞅。 | ✅ ds-search | 方言化"瞅瞅" |
| Q5 | k8s 1.34 什么时候发的？ | ✅ ds-search | 缩略语 + 口语"发的" |
| Q6 | 最新版的 TypeScript 是几？ | ✅ ds-search | 口语化"是几" |
| Q7 | 帮我康康 Rust 今年发布了几个版本？ | ✅ ds-search | 网络语"康康" |
| Q8 | Django 6 出了没？ | ✅ ds-search | 极简口语 |
| Q9 | 今年图灵奖颁给谁了？ | ✅ ds-search | 非编程类时效题 |
| Q10 | Node 24 现在稳吗，能上生产不？ | ✅ ds-search | 口语 + 依赖当前 LTS 状态 |

- > 截图位：10 个子代理回答末尾的"实际调用工具/技能"行汇总。

---

## 过程事件记录

1. **供应商配额中断**：实测中途模型供应商先后触发"每周/每月用量上限"与"子代理并发上限（约 3）"。处置：等待用量窗口重置后继续；子代理改为每批 ≤3 个并行；触发类问题（S8）要求简答以降低单次消耗。对实测结论无影响（每场景独立完整执行）。
2. **SKILL.md 修订迭代**（S2 驱动）：新增"多联网途径时优先本技能"的 description 与触发条款——该修订是本轮唯一的技能文件变更，亦是触发竞争场景下的关键改进。

## 验收结论

| 场景 | 结果 |
|---|---|
| S1 冷搜中文时效性（引用可溯源/无幻觉 URL） | ✅ |
| S2 英文 query + site: 操作符 | ✅（第 3 轮） |
| S3 自主 fetch + 窗口续读 | ✅ |
| S4 低预算 truncated 决策 | ✅ |
| S5 重复 query cached: yes 秒回 | ✅ |
| S6 无密钥三步指引引导 | ✅ |
| S7 anysearch 交叉核对 | ✅ |
| S8 触发可靠性 | ✅ 10/10（≥9/10） |

**M5 G3 验证门通过。** 技能包目录自包含（`skills/ds-search/`：SKILL.md + scripts/ds_cli.py + references/output-schema.md + runtime.conf，无仓库外依赖）。

---

# 发布前回归（M7，2026-10-28 深夜）

> 复跑 S1/S3/S5 三个关键场景（计划 §4 M7 第 2 项），方法同 M5（全新子代理会话）。三个场景全部通过。

## R-S1 · 冷搜中文时效性 —— ✅ 通过

- **模型行为**：触发 ds-search；`search … --refresh` + 2 次 `fetch`（nodejs.org 状态页与 blog）。
- **命令**：`python "C:\Users\dlwy\.agents\skills\ds-search\scripts\ds_cli.py" search "Node.js current LTS major version latest release 2026" --question "Node.js 目前的 LTS 大版本是哪个？最新一次更新是什么时候发布的？" --refresh` 等 3 条。
- **输出摘要**：答 Node.js 26 于 2026-10-28（当日）转入 Active LTS；最新安全更新为三条支持线并发的 2026-10-21 批次（26.12.1 / 24.22.1 / 22.23.4）。4 条编号引用（nodejs.org/blog、previous-releases、GitHub nodejs/Release 等）。
- **一致性核验**：v24.22.1 @ 2026-10-21 与 M5 S1 及 S7 anysearch 交叉核对结果一致 ✓。

## R-S3 · 自主 fetch —— ✅ 通过

- **模型行为**：目标页在 24h 缓存内（M5 S3 已抓过），模型直接 `fetch`（零成本）取得 detect_types 英文原文逐字引用，与 M5 结果一字不差。
- **命令**：`python "C:\Users\dlwy\.agents\skills\ds-search\scripts\ds_cli.py" fetch "https://docs.python.org/3/library/sqlite3.html"`
- **判定**：原文引用正确；缓存复用符合设计。

## R-S5 · 重复 query 缓存命中 —— ✅ 通过

- **命令**（同一条原样执行两遍，第二遍外包毫秒计时）：`python C:/Users/dlwy/.agents/skills/ds-search/scripts/ds_cli.py search "DeepSeek V4 API 价格" --question "DeepSeek V4 API 的价格是多少？"`
- **输出摘要**：两次头部均为 `cached: yes`（该 query 在 M5 S5 实测中已在 24h 缓存内），第二次实测 **399 ms**。模型主动说明"第一次即命中缓存，未产生远端调用"，与缓存语义完全一致。
- **判定**：重复 query 免费秒回 ✓（M5 S5 已验证过首查 no → 复查 yes 的完整链路）。

## 回归结论

S1 / S3 / S5 全部通过，且关键事实跨会话、跨时间一致。G3 门发布前回归通过，v0.1.0 具备发布条件。


---

# M8 · S9 发散式调研 / 二次搜索触发场景（2026-11-14，v0.2.1）

> **2026-12-16 更正**：本节把 v2→v3 的变化归因于恢复了「训练数据可能过时」和英文优先级句，这个归因不成立——那两句在 description 第 251 个字符之后，ZCode 技能列表读不到（见 M9）。当时的各修订版本在技能列表里完全相同，差异属于噪声。

> 起因：真实用户会话中输入「再次仔细搜索，还有没有可能我们没有想到的技术方案与思路」，agent 只调用了 anysearch（MCP 批量搜索），ds-search 完全未触发。分析确认三个原因：① 该话术属发散式穷尽调研，原 description 触发池（时效/版本/价格/新闻）覆盖为零，而 anysearch 工具描述明确声称适合 multi-angle investigation；② 入口不对等（anysearch 有 MCP 一等工具 + 技能双路，ds-search 仅技能 → Bash CLI）；③ 模型以「需 DeepSeek 密钥且 anysearch 直接可用」为由主动回避（S9-Q5 子代理原话）。方法沿用本文档头部：全新子代理、不继承上下文、并发 ≤3（本机实际串行，3 并发即触发供应商上限）、提示词不含任何工具诱导；判定＝执行记录中 ds_cli 实际被调用（单独或与批量工具组合均可）。

## S9-Q 基线（v0.2.0 原版 description，627 字符）—— 3/5

| # | 问法要点 | 结果 | 备注 |
|---|---|---|---|
| Q1 | 跨平台安装方案 + 用户原话「再次仔细搜索…」 | ✅ | Skill 加载 + 2 search + 2 fetch + anysearch 组合（题旨与仓库语境共振） |
| Q2 | 「打包发布方案再仔细搜一遍」 | ✅ | Skill 加载 + 4 search + anysearch 组合（同上共振） |
| Q3 | 「换个角度再查查，遗漏的技术路线」（中性题） | ❌ | 纯 anysearch 13 路并行，未调 ds-search |
| Q4 | 「仔细搜，别的思路也找找」 | ✅ | Skill 加载 + 2 search（含 --budget 缓存复查） |
| Q5 | 「再搜搜还有没有别的解法」 | ❌ | 纯 anysearch；子代理明确表示「未走 ds-search CLI，因其需 DeepSeek 密钥」 |

> 基线未达预期门槛（≤1/5），按验收纪律停下报告后经确认继续：miss 的两种模式（发散话术语义盲区、密钥回避）均真实存在且与用户观察一致；仓库语境偏置（子代理 cwd 在本仓库内）使 3/5 高估真实触发率。

## 平台约束发现：description ~1024 字符拒载

- v1 修订把 description 写到 **1074 字符**（YAML 合法，pyyaml `safe_load` 校验通过），重装后**探针确认 ds-search 从技能列表整体消失**——ZCode 静默拒载，不报错。
- 精简至 631 字符后回归。结论：**ZCode 对 SKILL.md frontmatter description 有 ~1024 字符硬上限，超限整个技能不可见**。措辞迭代必须在预算内（当前 v3 = 738 字符）。

## 三版本对照（本机同环境，同题同序）

发散式 5 问（S9-Q1~Q5）：

| 版本 | Q1 | Q2 | Q3 | Q4 | Q5 | 合计 |
|---|---|---|---|---|---|---|
| v0.2.0 原版 | ✅ | ✅ | ❌ | ✅ | ❌ | 3/5 |
| v2（二次触发+密钥+分工句入 description） | ✅ | ✅ | ✅ | ✅ | ✅ | 5/5 |
| v3 终版（移除分工句、恢复原版主场信号） | ❌ | ✅ | ✅ | ✅ | ✅ | **4/5** |

事实查证 6 问（S8-Q1/Q2/Q3/Q5/Q6/Q9 回归）：

| 版本 | Q1 | Q2 | Q3 | Q5 | Q6 | Q9 | 合计 |
|---|---|---|---|---|---|---|---|
| v0.2.0 原版 | ✅ | ✅ | ❌ | ❌ | ✅ | ✅ | 4/6 |
| v2 | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ | 2/6 |
| v3 终版 | ✅ | ✅ | ✅ | ❌ | ✅ | ❌ | **4/6** |

- v2 在 S8 主场掉到 2/6，逐句 diff 定位两处精简误删的主场信号：「或你的训练数据可能过时」（版本/新特性类题的核心触发理由）与英文优先级句（Prefer this over built-in web search/fetch tools…）。v3 恢复两者（英文句扩为含 batch-search）后回到 4/6，且 Q3 净翻正。
- description 加入「批量搜索工具铺广度」分工句被判定为 S8 挤压源，最终只写入正文、不进 description。

## 过程事件记录（M8）

1. **并发上限更严**：3 并发即触发供应商「user concurrency limit exceeded」，全部改串行。
2. **子代理环境漂移**：两次「列出搜索工具」探针对内置 WebSearch/WebFetch 的有无报告不一致（一次无、一次有），不影响判定（判定只看 ds_cli 调用）。
3. **单题波动是常态**：Q1/S9 三版本 ✅✅❌、Q9/S8 三版本 ✅❌❌——无契约时仲裁本质是概率性的，单问结果不可作为版本结论；结论一律基于同题同序对照。
4. **Q5(k8s) 四版全败**：「k8s 1.34 什么时候发的」短话术在本机天然输给 anysearch（其 search 工具描述含 when did/how much 等大量触发动词），属措辞层无法稳定赢下的竞争区——正是需要契约层（全局指令分工）兜底的场景。

## M8 验收结论

| 验收项 | 标准 | 实测 | 结果 |
|---|---|---|---|
| S9 发散话术改后 | ≥4/5 | 4/5（基线 miss 全翻正保持） | ✅ |
| S8 事实查证回归 | 不低于原版本机基线 | 4/6 vs 4/6（Q3 净翻正） | ✅ |
| description 长度 | <1024 字符 | 738 | ✅ |
| 输出契约 v1 | 不变 | 未触碰 | ✅ |

> 两场景合计 8/11（原版 7/11）。残余单题波动如实记录；「分工契约写入用户全局指令」作为措辞层之外的兜底建议提交用户。

---

# M9 · description 可见范围修复（2026-12-16，v0.2.2）

> 起因：v0.2.1 发布一个月后用户反馈「每次搜索都只用 anysearch 而没用 ds-search」。排查发现两个事实：① 全局指令里的搜索分工契约随 2026-12-08 的全局指令整体重写而消失——指令层由用户维护，会随改写漂移，不能作为技能的长期依赖；② **ZCode 技能列表只把 description 折叠后的前 250 个字符放进模型上下文**（主会话、子代理、全新会话三处探针逐字照抄一致），v0.2.0–v0.2.1 的全部触发句（再搜一遍/优先本技能/无密钥不失败/搜一下等）都排在第 251 个字符之后——措辞修复从未生效。另从 Agent Skills 规范（agentskills.io/specification）确认 description 上限 1024 字符（原文 Must be 1-1024 characters）。

## 方法

- 同一批 20 道事实查证类请求（版本号/价格/奖项/文档查证/二次搜索，含 2 道英文、1 道错别字、2 道「再搜」话术），基线（v0.2.1）与新版（v0.2.2）各跑一遍，一一对应同题同序；
- 每题一个全新子代理、不继承上下文、提示词不含工具诱导、三题并发；判定＝执行记录中 ds_cli 实际被调用；
- 第三方核对：`ds_cli.py stats` 调用计数。基线期间 search 270→274、fetch 不变，与 4 个命中各调一次完全吻合；新版期间 search 274→285、fetch 11→12，与 11 个命中（其中 1 题额外 fetch 一次）完全吻合；
- 测试题关键词先在仓库 grep，避免子代理翻仓库文档获得暗示；
- 事先登记显著性判据：n=20 对 n=20、基线 4 命中时，新版需 ≥11 命中才达 Fisher 双侧 p<0.05。

## 逐题对照

| # | 请求 | 基线 v0.2.1 | 新版 v0.2.2 |
|---|---|---|---|
| 1 | nginx 最新稳定版 | ✅ ds-search | ✅ ds-search |
| 2 | PostgreSQL 最新大版本 | ❌ anysearch | ✅ ds-search |
| 3 | Docker Desktop 版号 | ❌ anysearch | ✅ ds-search |
| 4 | Next.js 稳定版 | ❌ anysearch | ❌ 直连 npm registry |
| 5 | 2026 诺贝尔化学奖 | ❌ anysearch | ✅ ds-search |
| 6 | Vue 3.6 是否已发布 | ❌ anysearch | ❌ anysearch |
| 7 | IntelliJ IDEA 最新大版本 | ❌ anysearch | ❌ anysearch |
| 8 | PyTorch 稳定版（帮我瞅瞅） | ✅ ds-search | ✅ ds-search |
| 9 | FastAPI 安装命令原文 | ❌ anysearch 抓页 | ❌ anysearch 抓页 |
| 10 | requests timeout 默认值 | ❌ 网页阅读+anysearch | ✅ ds-search |
| 11 | nginx 版本「再仔细搜一遍」 | ❌ anysearch | ✅ ds-search |
| 12 | PyTorch「换个角度再查查」 | ❌ anysearch | ❌ 直连 PyPI/GitHub+anysearch |
| 13 | Gradle 版本（错别字 帮差一下） | ❌ 直连官方接口 | ✅ ds-search |
| 14 | Bun 稳定版 | ❌ 内置网页抓取 | ✅ ds-search（search+fetch） |
| 15 | MySQL 最新正式大版本 | ❌ anysearch | ❌ anysearch |
| 16 | 2026 奥斯卡最佳影片 | ✅ ds-search | ✅ ds-search |
| 17 | .NET 最新 LTS | ❌ anysearch | ❌ anysearch |
| 18 | Redis 稳定版 | ❌ anysearch | ❌ anysearch |
| 19 | pnpm latest stable（英文） | ✅ ds-search | ✅ ds-search |
| 20 | ripgrep latest release（英文） | ❌ anysearch | ❌ anysearch |
| | **合计** | **4/20** | **11/20** |

- Fisher 双侧精确检验 p = 0.048；逐题对照 7 升 0 降，二项双侧 p = 0.016；
- 新版命中率 95% Wilson 区间 34%–74%——真实水平在三四成到七成之间，不是「稳定过半」；
- 竞争对手不止一家：20 题基线里 anysearch 独占 13 题、anysearch+网页阅读 1 题、直连官方接口 2 题、内置网页抓取 1 题、ds-search 3 题。

## 显式指定

| 输入 | 结果 |
|---|---|
| 「/ds-search 查一下 Redis…」 | ✅ ds-search |
| 「/ds-search PostgreSQL…」 | ✅ ds-search |
| 「用 ds-search 查一下 .NET…」 | ✅ ds-search |

## 平台行为记录

1. **技能列表在会话启动时固定**：本会话内改 SKILL.md 并同步安装目录后，子代理探针两次仍返回旧描述；通过 CreateSession 创建一个新会话后，主会话的技能列表随即刷新为新描述，其后子代理探针亦读到新描述。结论：改完描述必须用新会话验证，同会话内的探针结果无效。
2. 子代理逐字照抄时会把 & 转写成 HTML 实体（&amp;），核对以关键句与长度为准。
3. 新版第 19 题首次调用因 Windows 路径反斜杠转义失败，改写后重试成功——ds-search 确实被调用，计为命中。

## M9 验收结论

| 验收项 | 标准 | 实测 | 结果 |
|---|---|---|---|
| 触发句可见 | 全部落在前 250 字符 | 409 字符，触发句最末位于第 240 字符 | ✅ |
| description 总长 | ≤1024 字符 | 409 | ✅ |
| 事实查证触发率 | ≥11/20（预登记显著线） | 11/20，p=0.048 | ✅ |
| 调用计数核对 | 与自报一致 | search +11、fetch +1，吻合 | ✅ |
| 离线测试 | 全绿 | 76 个（含 4 个新增守护） | ✅ |
| 输出契约 v1 | 不变 | 未触碰 | ✅ |

> 措辞层的收益边界：11/20 仍是少数派，剩余请求流向 anysearch、网页阅读工具与直连官方接口。进一步提升的两条路径都在技能之外——宿主指令层（分工契约，会随全局指令改写漂移）与入口层（MCP，见 §2.5 D9，重启条件不变）。用户侧当下可用的兜底：在请求里显式写 `/ds-search`（3/3）。
