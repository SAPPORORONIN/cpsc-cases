# CPSC CASES

美国 CPSC（消费品安全委员会）召回里的**纺织相关消费品**（服装、纺织类玩具、家纺）召回看板的数据仓库。目标是按缺陷类型统计召回，每条都能点回 CPSC 官方公告。

> 当前进度：**第 1a 批（数据层和全量分布报告）**。还没有筛选、分类和看板页面，那是 1b。所有数字都是召回记录条数，不是发生率或风险率。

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
integrations/textile-quality-cases.json   将来联动的映射文件，构建阶段为空
docs/architecture.md、docs/plan.md  定稿方案（架构为准）
docs/decisions.md                   决策日志（D-01 至 D-14）和评审来源（R-01）
sources.md                          来源登记
scripts/                            拉取、标准化、报告、校验（只用 Python 标准库）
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
python3 scripts/check.py                      # 全部校验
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
| snapshots | 快照清单字段齐全，本地有文件时哈希一致；未上传到 Release 的给警告（1b 起按 D-14 改为失败） | 不合并 |
| integrations | 映射文件合法；不为空时左边的 id 必须在 `vocab/`（1a 没有词表，所以必须为空） | 不合并 |
| sources | `sources.md` 登记了 SR-01 至 SR-04（带官方链接）和 R-01 | 不合并 |
| 数据问题 | 标题与链接不符、链接写法、日期顺序等（见分布报告第 12 节） | 只警告 |

## 标准化做了什么

只统一格式，不改原文：日期统一成 YYYY-MM-DD；链接统一成 `https://www.cpsc.gov/...`（`http`、缺 `www`、`hhttps://` 之类的明显笔误、空格、`utm_` 跟踪参数），原始写法留在 `url_raw`，每项改动记在 `url_fixes`；召回编号另存公告写法（如 `26-625`）。字符串去掉首尾空白，空串记为 null。

## 后续批次

1b：按本报告校准并冻结词表、筛选规则和人工覆盖表、四维分类、金标准集、漏检审计、隔离条件、定时工作流、简单统计页和召回列表。每一批都走：新分支 → 全部检查 → 独立只读复核 → 决策人确认 → 一次提交合并到 main。
