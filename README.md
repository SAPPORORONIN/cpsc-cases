# CPSC CASES

美国 CPSC（消费品安全委员会）召回里的**纺织相关消费品**（服装、纺织类玩具、家纺）召回看板的数据仓库。目标是按缺陷类型统计召回，每条都能点回 CPSC 官方公告。

> 当前进度：**第 2、3 批（预防环节对应表、趋势图、风险卡）上线**。2020 年起收录 232 条（服装 163、家纺 43、纺织玩具 26）。所有数字都是召回次数，不是发生率或风险率。

## 数据来源

- CPSC 官方召回接口（Recalls Retrieval Web Services）：`https://www.saferproducts.gov/RestWebServices/Recall`，JSON 格式，逐年分段拉取。
- 接口说明见 `sources.md`（SR-01 至 SR-04）。只取官方原文，不凭记忆补写；每条召回的出处是它自己的 cpsc.gov 公告链接。
- 2026-12-25 首次全量取数：全接口 10144 条（1973 年起），本项目范围（2020-01-01 起）2393 条。

## 目录

```
data/raw/changes/YYYY-MM.jsonl.gz   原始记录变更日志：2020 年起的新增和改动记录原样存放，每行带取数时间
data/raw/fetch-log.jsonl            每次取数一行：模式、分段 URL 和条数、新增/改动/消失条数
data/raw/snapshots.json             月度全量快照清单（文件名、条数、大小、SHA-256、对应的 Release 标签）
data/recalls/recalls.jsonl          标准化记录（2020 年起全接口，未筛类目），一行一条召回，按 RecallID 排序
reports/distribution-1a.md          全量分布报告（自动生成，不手改）
reports/distribution-1a.json        同一份报告的机器可读版，给 1b 用
config/keywords-1a.json             分布报告用的诊断关键词（不是 1b 冻结的筛选词表）
integrations/us-reg-monitor.json    将来和 SAPPORORONIN/us-reg-monitor 联动的映射文件，目前为空（D-25）
docs/architecture.md、docs/plan.md  定稿方案（架构为准）
docs/decisions.md                   决策日志和评审来源的唯一正本（D-01 至 D-27，R-01 至 R-02）
rules/filter.json、rules/overrides.json             收录筛选规则和人工覆盖表
rules/classify.json、rules/classify_overrides.json 四维分类规则和人工标签
rules/prevention_map.json           失效机理 → 预防环节对应表（推断，第 2 批）
rules/events.json                   趋势图的执法 / 政策事件标注，每条要有官方来源登记（第 2 批）
cards/                              风险卡（第 3 批）：每张卡只写法规和测试方法、常见根因，数字由 scripts/cards.py 生成
vocab/                              品类、危害、机理、法规、预防环节词表；vocab/published/ids.json 是已发布 id 清单
data/recalls/scope.jsonl            每条召回（2020 年起全接口）收不收、归哪类、依据原文
data/recalls/classified.jsonl       收录召回的四维分类，每个标签附规则编号和原文依据
golden/gold-1b.jsonl                金标准集 120 条
audit/2026-12-25.json               第一次漏检审计（抽样和逐条判定）
reports/findings-1b.md              1b 结果和需要知道的事
.github/workflows/update.yml        定时更新、隔离、校验、自动提交和 Pages 部署
sources.md                          来源登记（SR- 指引页，EC- eCFR 法规正文，US- 美国法典，FR- 联邦公报）
sources/ecfr.json                   法规正文（eCFR、美国法典、联邦公报）的机读记录：链接、接口地址、版本日期、哈希、逐字摘录（D-23）
reports/findings-ecfr.md            法规原文核对结果和待定事项
scripts/                            拉取、标准化、报告、校验、看板（只用 Python 标准库）
tests/                              测试（合成数据，不是 CPSC 记录）
```

## 原始数据怎么存（方案 3.2）

- **git 里只存 2020 年起记录的变化**（决策 D-14）：每次取数后按 RecallID 比对每条原始记录的内容哈希，只把 2020-01-01 起新增和内容变了的记录原样追加到当月的变更日志；全量取数时，原来有、这次没有的记录记一条“消失”事件。没变化的记录不重复存。
- **月度全量快照不进 git**：每月第一次全量取数的完整返回（全部年份）压成一个文件，作为 GitHub Release 附件保存（标签 `snapshot-YYYY-MM`），git 里只记清单。保留最近 24 个月，更早的每年留 12 月那份。2020 年前的记录只在这些快照里；快照没传上去算校验失败（D-14，1b 的工作流落实）。
- 从变更日志可以重建 2020 年起任意一次取数时的原始数据；规则变了可以重算，不必再拉。

## 怎么运行

```bash
python3 scripts/fetch.py --mode full --verify-unfiltered   # 全量：1973 年起逐年拉取（每段间隔 2 秒），再用一次不带日期条件的整表查询核对有没有分段漏掉的记录；更新变更日志、取数日志和月度快照
python3 scripts/fetch.py --mode incremental   # 增量：LastPublishDate 在最近 14 天内的记录
python3 scripts/normalize.py                  # 生成标准化记录
python3 scripts/report.py                     # 生成分布报告
python3 scripts/scope.py                      # 收录筛选
python3 scripts/ecfr.py verify                # 重新从 eCFR、美国法典、联邦公报取正文，核对哈希和逐字摘录（要联网，手动运行）
python3 scripts/classify.py                   # 四维分类
python3 scripts/check.py                      # 全部校验
python3 scripts/gold.py                       # 金标准集复现
python3 scripts/audit.py report               # 漏检审计结果
python3 scripts/build_site.py                 # 生成看板到 build/site/（样式表在 scripts/site_style.py，D-26）
python3 scripts/site_diff.py --ref <起点提交>  # 只改样式时：起点和当前各构建一次，逐页比对整棵元素树和数据文件，必须零差异（D-26、D-27）
python3 scripts/snapshot_release.py verify    # 核对 Release 快照哈希（要联网）
python3 -m unittest discover -s tests         # 测试
```

每周全量请带上 `--verify-unfiltered`：`sources.md` SR-04 说的“逐年分段之和等于整表查询条数”就是靠这个开关核对的，不带时只按年分段拉取，不做这项核对。

`fetch.py` 写入前先检查：每条都要有整数 RecallID；全量取数的记录数不能少于上一次全量的 99%（否则什么都不写，退出码 3）。

## 校验（`scripts/check.py`）

| 校验 | 内容 | 失败时 |
|---|---|---|
| raw-log | 变更日志能解析；事件类型、RecallID、取数时间合法且按追加顺序；存的哈希和记录内容一致；只含 2020 年起的记录 | 不合并 |
| fetch-log | 每行取数日志字段齐全 | 不合并 |
| count-drop | 最近一次全量的记录数（全部年份、2020 年起分别算）不少于上一次全量的 99% | 不合并 |
| structure | 标准化记录必填字段、日期格式、链接是 cpsc.gov 召回公告地址、RecallID 不重复、日期在 2020-01-01 之后 | 不合并 |
| reproducible | 标准化记录和分布报告与从原始数据重新生成的结果逐字节相同 | 不合并 |
| snapshots | 快照清单字段齐全，本地有文件时哈希一致；未上传到 Release 的算失败（D-14）；Release 附件哈希由 `snapshot_release.py verify` 核对 | 不合并 |
| integrations | `integrations/` 只有 `us-reg-monitor.json` 一个文件（D-25），`target` 对得上，文件合法；不为空时左边的 id 必须在 `vocab/`（1a 没有词表，所以必须为空）；不读外部仓库 | 不合并 |
| sources | `sources.md` 登记了 SR-01 至 SR-04（带官方链接）和 R-01 | 不合并 |
| decisions | `docs/decisions.md` 的 D、R 编号唯一且连续；方案第 8 节只留链接（R-02） | 不合并 |
| vocab | 词表 id 唯一；已发布 id 不能删除或改名 | 不合并 |
| rules | 规则能解析；覆盖表每条有理由和原文依据 | 不合并 |
| references | 用到的 id 都在词表里；每个标签有原文依据；法规出处已登记 | 不合并 |
| reproducible | scope 和 classified 与重新生成的结果相同 | 不合并 |
| gold | 金标准集全部复现 | 不合并 |
| counting | 第 4 节计数口径的加总关系 | 不合并 |
| audit | 漏检审计逐条判定完，估计值没超上限 | 不合并 |
| ecfr | 每个法规 id 有正文出处（`vocab/regulations.json` 的 `ecfr`、`usc` 字段 → `sources.md` 的 EC、US 行和 `sources/ecfr.json`），摘录逐字在来源行里；没核到的列为待核（D-23、D-24） | 不合并（待核只警告） |
| 数据问题 | 标题与链接不符、链接写法、日期顺序等（见分布报告第 12 节） | 只警告 |

## 标准化做了什么

只统一格式，不改原文：日期统一成 YYYY-MM-DD；链接统一成 `https://www.cpsc.gov/...`（`http`、缺 `www`、`hhttps://` 之类的明显笔误、空格、`utm_` 跟踪参数），原始写法留在 `url_raw`，每项改动记在 `url_fixes`；召回编号另存公告写法（如 `26-625`）。字符串去掉首尾空白，空串记为 null。

## 定时更新（`.github/workflows/update.yml`）

周一到周六 10:17 UTC 增量（最近 14 天），周日 10:17 UTC 全量。顺序：取数 → 标准化 → 分布报告 → 筛选 → 分类 → 隔离检查（5 个条件，任一触发就不提交、不部署，按条件开 issue，同一条件未解决前只追加评论）→ 新的月度快照上传 Release 并核对哈希 → 全部校验、金标准集、测试 → 数据提交到 main → 更新唯一的“待归类”issue → 生成并部署看板。合并到 main 时只跑校验和部署。

### 隔离以后怎么放行

1. 打开隔离开出的 issue（标签 `quarantine:Q1` 到 `quarantine:Q5`），看列出的召回编号和数字，到 cpsc.gov 公告原文核对：是 CPSC 真的改了原文或集中发布，还是取数、规则出了问题。
2. 如果是规则或数据问题，走分批流程修，不放行。
3. 如果核对后数据没问题：Actions → update → Run workflow，mode 选 incremental（Q1 选 full），accept 填要放行的条件（如 `Q4`，多个用逗号 `Q2,Q4`）。所填条件只对这一次跳过，其他条件照常隔离；accept=Q1 时全量取数带 `--force` 写入。
4. 运行通过后在 issue 里写明核对结论和运行记录链接，再关闭 issue。

### 上线时要做的设置（只有仓库管理员能做）

1. Settings → Pages → Build and deployment → Source 选 **GitHub Actions**。
2. Settings → Actions → General → Workflow permissions 选 **Read and write permissions**（工作流要把数据提交回 main、开 issue、建 Release）。

## 看板页面

总览、趋势（三年滚动合计，“原文写明违反强制标准 / 原文未写明（缺陷召回）”和日历年 / 财年切换，执法和政策事件标注）、按机理（类目族 × 机理族矩阵，儿童睡衣单独一行）、预防环节（推断）、风险卡、召回列表、口径与数据质量。

## 后续批次

第 2、3 批已合成一批完成（D-19 至 D-22）：预防环节对应表和视图、趋势图、10 张风险卡（门槛：格子 ≥5 条，或报告死亡或报告伤害；5 张完整版、5 张简版）、接近门槛观察清单。以后：观察清单里的格子达到门槛时补写卡；2010–2019 年历史参照；2020 年前的数据回补（D-01）。每一批都走：新分支 → 全部检查 → 独立只读复核 → 决策人确认 → 一次提交合并到 main。
