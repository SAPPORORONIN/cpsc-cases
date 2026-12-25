# 第 1a 批：分布报告要点和对 1b 的影响

- 日期：2026-12-25；数据：2026-12-25T02:12:37Z 全量取数（`data/raw/fetch-log.jsonl` 第 1 行）
- 2026-12-25 按第 1a 批只读复核的建议修订（Units 计数措辞、Recall Alert 标为推断、22-164 链接）。
- 本文是人写的解读，数字都摘自自动生成的 `distribution-1a.md`（节号对应）。“推断”标明的是我的判断，不是官方说法。

## 数据层确认的事实

1. **取数完整**：逐年分段（1973–2026）之和 10144 条，和不带日期条件的整表查询条数相同，没有分段漏掉的记录（第 1 节）。2020 年起 2393 条。
2. **财年推断成立**：2393 条召回编号前两位全部等于“按 10 月 1 日起算”从召回日期推出的财年后两位；链接里的 `/Recalls/YYYY/` 年份也全部一致（第 3 节）。看板的“财年”切换可以直接用编号前缀。
3. **类别字段基本没用**：`Products.Type`/`CategoryID` 2020–2025 年全空，2026-08-27 起才有（2026 年 30.9%）。`Hazards.HazardType` 和 `SoldAtLabel` 全空（第 4、5 节）。1b 筛选只能以文字为主，类别字段只能辅助 2026-08 以后的记录。
4. **每条召回只有一个产品行**：2020 年起没有一条召回有多个 `Products` 行（第 9 节）。Units 就是这一行的 `NumberOfUnits`，不存在按召回汇总的问题。写法约 94% 是 “About N” 或 “About N（括号里加拿大/墨西哥另售）”；不带 About 的数字 38 行（其中 34 行只有数字，4 行数字后带括号补充）；其余 102 行是 “About 2.2 million”、“About 111,000 units have been sold in the United States and about 1,800 in Mexico” 这类，另有 1 行为空。建议 1b 解析时只取美国数量，解析不了的记“未披露”。
5. **Injuries 是叙述句**，不是计数（第 9 节）。要统计伤害、死亡，1b 得写解析规则，或者只做“有无伤害报告”。
6. **发布日几乎都是周四**：2029/2393（第 3 节）。每日增量的 14 天窗口足够覆盖。
7. **CPSC 会改旧公告**：LastPublishDate 晚于召回日期的 352 条（第 10 节）；另外有 10 条 2020 年前的召回在 2026 年被重新发布（推断为公告页更新）。所以每周全量重拉是必要的。

## 对 1b 词表和筛选规则的影响

1. **标题不可靠，不能单靠标题筛**：5 条召回的标题是另一条召回的（第 12 节）。和本项目直接相关的两条：
   - 26-554：标题写冷藏箱，产品和描述是**儿童睡衣**（违反儿童睡衣燃烧性标准）。只看标题会漏收。
   - 26-227：标题写 Hobby Lobby **毛绒玩具**，产品和描述是地上泳池。只看标题会误收。
   1b 的筛选应以 `Products.Name` + `Description` + 链接为主，标题为辅；这些记录进人工覆盖表和金标准集负例/边界例。
2. **最大的误收来源是 “Clothing Storage Units”**：标题或产品名命中 “clothing” 的 69 条里，59 条后面紧跟 “storage”（衣柜/五斗柜，第 8 节）。还有 “garment steamers”、“fabric dressers”。这些要进排除清单。
3. **关键词命中量级**（推断）：三组关键词在标题或产品名里任一命中 271 条，减去衣柜等明显误收后，2020 年起范围内大约 200 条上下，每年 10 到 66 条，2025–2026 明显增多（第 8 节）。纺织玩具组只命中 15 条（标题或产品名），比方案估计少，1b 要专门做漏检审计的风险层。
4. **方案里的很多关键词 2020 年起一次都没出现**：pyjama、wearable blanket、onesie、comforter、duvet、pillowcase、curtain、swaddle、pet bed、cloth doll、puppet 等（第 8 节）。词表冻结时保留它们没有坏处，但不要指望它们贡献数量。
5. **“throw”、“shirt”、“sheet” 主要出现在召回描述里**（如 “throw away”），只在标题或产品名里算数（第 8 节）。
6. **危害说法很规整，适合规则归类**：99% 的标题有 “Due to …”；危害词前几名是 fire、burn、fall、injury、entrapment、crash、laceration、choking（全接口，不只纺织，第 6 节）。381 条标题带 “(Recall Alert)”。推断：这是 CPSC 的一种发布形式（还没有找到官方说明），1b 可以先单列一个属性，补到官方出处再写定义。
7. **法规说法有多种写法**：同一个意思有 “Violate(s) Mandatory Standard for …”、“Violation of Federal … Standard(s)”、“Fail(s) to Meet …” 等，单复数、有没有 “the” 都不统一（第 7 节）。1b 的法规规则要按语义归并，比如燃烧性有 “Violation of Federal Flammability Standards”、“Violates Mandatory Flammability Standards for Children's Sleepwear”、“fail to meet the federal flammability standards for children's sleepwear”。

## 数据问题（警告，不阻止上线）

见报告第 12 节：标题与链接不符 5 条；链接写法不统一 135 条（2026-08-27 起 CPSC 链接普遍不带 `www`，另有空格、`utm_` 参数，已统一，原样留在 `url_raw`）；链接开头笔误 2 条（`hhttps://`、`https:/`，已修正）；两条召回（22-161、22-164）共用一个链接，是 22-164 的链接写错了，指向 22-161 的 Walgreens 对乙酰氨基酚公告（复核时打开 22-164 自己的公告页核对过：编号 22-164，数量 About 25,660；报告第 12 节按标题和链接的主体词也判断出是 22-164）。1b 的数据问题里单列“链接指向另一条召回”一类，看板上这条要改用正确的公告链接（走人工覆盖表）；4 条 LastPublishDate 早一天；2 条没有危害描述；1 条 RemedyOptions 里是整句话。
