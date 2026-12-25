# CPSC 召回看板：方案（第一步，只有方案，没有代码）

- 日期：2026-12-25（第 4 版。第 2 版：D-01 至 D-07 和 API 说明页；第 3 版：D-08 至 D-13，cpsc-cases 独立开发；第 4 版：按评审意见 R-01 修订；第 4.1 版：D-25 联动对象改为 us-reg-monitor）
- 状态：定稿；和 `architecture.md` 冲突时以 `architecture.md` 为准（含 D-14 对原始数据存放范围的修订）
- 配套文件：`architecture.md`。两份冲突时以 `architecture.md` 为准。**决策日志和评审来源只记在 `docs/decisions.md`（唯一正本，D-15）**，本文件用编号引用。
- 第 4 版的变化：计数口径以 `architecture.md` 第 4 节为准；收录口径写明为“纺织相关消费品”（2.1）；第 1 批拆成 1a/1b（`architecture.md` 第 5 节）；第 6 节的校验、隔离条件、快照存储、issue 去重改为引用 `architecture.md` 3.2、3.6；正文的“JAX 定”改为决策编号。
- 第 4.1 版的变化（D-25）：将来联动的对象改为只有 SAPPORORONIN/us-reg-monitor，取代 D-09 的 textile-quality-cases；怎么联动等它的看板基础搭好后再定（`architecture.md` 第 6 节）。本文件里关于案例库（textile-quality-cases）的对照、缺口和仓库比较保留为第一步的分析记录，不再是联动目标。

### 已定事项速查（完整决策日志和 JAX 原话见 `docs/decisions.md`）

| # | 问题 | 决定（编号见 `docs/decisions.md`） |
|---|---|---|
| 1 | 起始年份 | 2020 年起（以后有余力再往前补） |
| 2 | 仓库 | 新开公开仓库 `cpsc-cases`，站点标题 “CPSC CASES”，Pages 地址会是 `https://sappororonin.github.io/cpsc-cases/` |
| 3 | 数据更新 | 按建议用方案 A：校验通过的数据由工作流直接提交到 main；规则和代码改动走分批流程 |
| 4 | 边界品类 | 婴儿躺椅、鞋类不收；电热毯、加热垫、睡袋、宠物床、帽、包（含毛绒包）、服装套装里的首饰配件都收 |
| 5 | 非纺织失效 | 电热毯过热算进总数；对不上的由我们补 |
| 6 | 案例库对不上的 5 块 | 由我们继续补；第 3 版起在 cpsc-cases 自己的词表里用机理级 id 直接覆盖，不改案例库 |
| 8 | 仓库名（01:54Z） | `cpsc-cases`，站点标题 “CPSC CASES” |
| 9 | 桑拿毯（01:54Z） | 归家纺；电热家纺（电热毯、加热垫、桑拿毯）作为家纺子类目单列 |
| 10 | 和案例库的关系（01:54Z） | 构建阶段 cpsc-cases 完全独立：证据、分类、风险卡都放在新仓库，不读、不改 textile-quality-cases；两个都搭好后再联动（联动对象已由 D-25 改为只有 us-reg-monitor，见第 12 行） |
| 11 | 四维分类、机理级 id、推断层公开显示（01:54Z） | 同意 |
| 7 | 第一批范围 | D-07 的范围不变；按 R-01 拆成 1a（数据层和全量分布报告）、1b（筛选、分类、金标准集、校验、简单页面），见 `architecture.md` 第 5 节 |
| 12 | 联动对象（07:40Z，D-25） | 将来只和 SAPPORORONIN/us-reg-monitor 联动，不再和 textile-quality-cases 联动；怎么联动等 us-reg-monitor 看板基础搭好后再定 |
- 对照的案例库版本：SAPPORORONIN/textile-quality-cases main `07c55fc`（2026-12-22，只读克隆）
- 范围：美国 CPSC 召回里的服装、纺织类玩具、家纺三类，按缺陷类型统计，做成 GitHub Pages 静态看板，并对到案例库的失效模式（`registry/taxonomy.json` 的 `failureModes`）、案例和工厂 SOP。

> **第 3 版提示**：第 3、4、5 节里出现的案例库 failureMode、案例、SOP、法规 id，只是“将来联动时的参考”，构建阶段不用、不校验。**第 4.1 版（D-25）**：联动对象已改为只有 us-reg-monitor，这些案例库对照只作历史参考。cpsc-cases 的分类体系以 `architecture.md` 3.3 为准。

> 关于本方案里的抽样数据：本会话直连 saferproducts.gov 和 cpsc.gov 被代理拦截，抽样是用网页抓取工具读 CPSC 召回接口返回的 JSON 和召回公告页。这个工具对长页面会截断，并由一个小模型摘要，所以下文抽样只用来说明口径。第一批写代码时由脚本全量拉取，逐条复核。

---

## 0. 一页结论

1. **数据源**：用 CPSC 官方召回接口（Recall Retrieval Web Services），JSON 输出，最早记录到 1973 年；看板从 2020 年起。每条记录带官方召回公告链接。接口没有官方的“缺陷类型”字段可用（`HazardType` 在抽到的记录里全是空），缺陷类型要从危害描述文字里归类。
2. **筛选**：三类按“产品是不是以纺织品为主”来收，用产品名关键词 + 旧版产品类别 ID（2016 年前有）+ 新版产品类别（2026 年下半年开始有），再加排除清单。收进来的召回如果缺陷不是纺织材料或缝制造成的（比如电热毯过热），照样算进总数，归到自己的缺陷类型；案例库暂时没有对应的，由我们补（见 3.3）。
3. **缺陷对照**：cpsc-cases 用自己的机理级词表（见 `architecture.md` 3.3）；下面第 3 节的 17 个缺陷类型和它们对案例库 10 个 failureMode 的对照，原先留作将来联动的初稿；D-25 起联动对象改为 us-reg-monitor，这张对照只作历史参考。窒息/闷堵设计、线头缠绕、绳带长度（非服装）、电气发热这几类现有分类覆盖不到，单列。
4. **看板**：按年份 × 类目 × 缺陷类型统计，每条召回点回 CPSC 官方公告，每个机理点到 cpsc-cases 自己的风险卡（第 3 版：构建阶段不链案例库）。
5. **仓库**：新开公开仓库 `cpsc-cases`，构建阶段独立，不和案例库互相引用。理由：案例库是虚构示例案例库，有严格校验和人工审批节奏，真实数据每天自动更新放进去会冲突。
6. **自动更新**：GitHub Actions 每天拉增量、每周全量重拉，跑校验，通过才部署；出现无法归类的新召回就开 issue 等人工归类。

---

## 1. 数据来源

### 1.1 官方接口

| 项目 | 内容 | 来源 |
|---|---|---|
| 接口名 | CPSC Recalls Retrieval Web Services（《Programmers Guide》Version 1.4，2018-09-17） | https://www.cpsc.gov/s3fs-public/RecallRetrievalWebServicesProgrammersGuide20180917.pdf （网页抓取工具读到的存档副本，取回于 2026-12-24） |
| 地址 | `https://www.saferproducts.gov/RestWebServices/Recall`；无子集合的扁平版 `.../RecallDelimited` | 同上 |
| 格式 | 参数 `format`：XML 或 JSON，默认 XML | 同上 |
| 查询参数 | RecallID, RecallNumber, RecallDateStart, RecallDateEnd, LastPublishDateStart, LastPublishDateEnd, RecallURL, RecallTitle, ConsumerContact, RecallDescription, ProductName, InconjunctionURL, ImageURL, Injury, Manufacturer, Retailer, Importer, Distributor, ManufacturerCountry, UPC, Hazard, Remedy, RemedyOption。指南原文：“perform a case insensitive search … using a wildcard search”，参数名 “must be spelled exactly as in the above list” | 同上 |
| 记录数 | 指南原文（含原文错字）：“the API will retrieve ALL exiting recall records, a count exceedinf 8,000, as of September, 2018” | 同上 |
| 数据集登记 | data.gov 登记为 “Recalls API”，发布方 U.S. Consumer Product Safety Commission，许可 `http://www.usa.gov/publicdomain/label/1.0/`（公有领域标记），modified 2021-03-01，时间覆盖和更新频率未填 | https://catalog-beta.data.gov/dataset/recalls-api |
| API 说明页 | 原文：“The information is publicly available to consumers and businesses as well as software and application developers.”；“The recall data can be retrieved in XML or in JSON.”；“The API provides machine readable access to publicly available recall information visible on cpsc.gov.” 页面另给了 `ProductName=Toddler` 的示例。**页面没有写更新频率，也没有使用条款、调用限制。** 页面示例链接里用的是 `Title=Child`，指南参数表里是 `RecallTitle`，第一批以指南写法为准并实测两种写法 | https://www.cpsc.gov/Recalls/CPSC-Recalls-Application-Program-Interface-API-Information （JAX 2026-12-25 09:39 打印的 PDF，存于 `/mnt/project-files/cpsc/sources/`，不进仓库） |

### 1.2 字段（2026-12-25 实际调用返回）

单值字段：`RecallID`、`RecallNumber`、`RecallDate`、`Description`、`URL`、`Title`、`ConsumerContact`、`LastPublishDate`、`SoldAtLabel`（指南字段表里没有，返回里有）。

集合字段：

| 集合 | 子字段 | 看板用途 |
|---|---|---|
| Products | Name, Description, Model, Type, CategoryID, NumberOfUnits | 类目筛选、召回数量 |
| Hazards | Name, HazardType, HazardTypeID | 缺陷归类（只用 Name；HazardType 抽到的都是空） |
| Remedies / RemedyOptions | Name / Option | 处置方式（退款、更换、维修） |
| Injuries | Name | 是否有伤害报告 |
| Manufacturers / Importers / Distributors / Retailers | Name, CompanyID | 公司名（正文可写，CPSC 已公开） |
| ManufacturerCountries | Country | 产地统计 |
| Images | URL, Caption | 不用（不在看板转载图片） |
| Inconjunctions / ProductUPCs | URL / UPC | 不用 |

召回公告页（例如 Madewell 毛衣召回 26-625）另有 Units、Incidents/Injuries、Sold At、Importer、Manufactured In 这些标注字段，和接口里的集合字段对应。看板以接口数据为准，公告页只做链接。

### 1.3 年份范围

- 最早：查询 `RecallDateEnd=1975-12-31` 返回的最后一条是召回编号 73003，日期 1973-06-08。
- 最新：抽样里最新是 2026-12-17（召回编号 27147、27137）。
- 字段完整度随年份变化（抽样观察，第一批全量统计后确认）：
  - 1990 年前后的记录，Hazards 常为空或只有一个词（如 “Choking”）。
  - 2000 年代到 2016 年左右，`Products.Type` / `CategoryID` 有值，是一套旧类别（例如 1851 Blankets、2182 Toy Animals Stuffed/Not Stuffed、1887 Clothing (Children)、67595 Nightwear、67596 Outerwear、1867 Bumper Pads）。
  - 2017 年到 2026 年中，`Type` / `CategoryID` 基本为空。
  - 2026 年 8 月起出现新类别（例如 19 Clothing、123 Nightwear、215 Electric Heating Pads、722 Swings or Swing Sets）。
  - 所以类目不能只靠类别字段，必须以关键词为主。

### 1.4 更新方式

- 官方指南、API 说明页和 data.gov 登记都**没有写更新频率**。API 说明页只说接口提供 cpsc.gov 上可见的公开召回信息，所以看板按“cpsc.gov 发布了，接口就有”设计，并用每日增量 + 每周全量兜底。
- 使用条款：三处都没有写调用限制或使用条款；data.gov 标的是公有领域标记。工作流会控制请求频率（按年份分段、每段之间停顿），并在请求头里写明是开源看板的抓取程序，不写个人信息。
- `LastPublishDate` 字段和 `LastPublishDateStart/End` 参数可以取“最近改过或新发布”的记录，适合增量拉取。指南没有定义这个字段的含义，第一批用实际数据验证。
- 抽样里的召回日期 2026-12-17、2026-11-19、2026-10-29、2026-09-10、2026-07-16 都是星期四。这是我从数据推断的规律，不是官方说法。

### 1.5 年份的两种算法

- `URL` 路径里的年份和召回日期不一定一致：2026-10-29 至 2026-12-17 的召回在 `/Recalls/2027/` 下，召回编号以 27 开头（如 27147）；2026-09-10 的在 `/Recalls/2026/`。看起来是按 CPSC 财年（10 月开始）编号，这是推断，第一批核对。
- 看板默认按 `RecallDate` 的日历年统计，另给“按财年”的切换（财年取召回编号前两位）。

### 1.6 已发现的数据问题（第一批写校验）

- 标题和链接对不上：抽样里有两条，网页抓取工具报告标题说的是另一件产品，链接和描述是本条（RecallID 10585：标题是毛绒玩具，链接和危害描述是泳池；召回编号 26554：标题是冷藏箱，链接和描述是儿童睡衣）。需要在全量数据里用脚本复核，确认后在校验里标出，归类以 `Description` + `Hazards` + 链接为准。
- 链接域名有 `www.cpsc.gov` 和 `cpsc.gov` 两种，入库时统一。
- `RecallNumber` 在接口里是 `26625`，公告页写作 `26-625`，看板显示公告页写法。
- 指南的 XML 和 JSON 示例对同一条记录给了不同 `RecallDate`（2014-09-30 vs 2016-12-20），日期以接口实际返回为准，异常值进校验报告。

---

## 2. 三个类目的筛选口径

### 2.1 总原则

0. **收录口径是“纺织相关消费品”**（R-01，取舍见 D-04、D-08）：以纺织品为主体的服装、玩具、家纺为核心，另按决定收帽、包、服装套装里的首饰配件、睡袋、宠物床和电热家纺，排除鞋类和婴儿躺椅。它已经不是严格的“纺织品为主体”，看板口径页逐项写明取舍理由，总数按这个口径理解。
1. **按产品收，不按缺陷收**：产品以纺织品为主体（面料、填充、纱线制成）就收进类目。
2. **缺陷照实归类、全部计数**（D-05）：电气发热、电池、磁铁、结构跌落等也算进总数，各归各的缺陷类型，在看板上标出“非纺织材料机理”，方便按需筛掉。
3. **关键词打在** `Title`、`Products.Name`、`Products.Description`、`Description` 上；类别 ID 只作辅助。
4. **一条召回只进一个类目**（计数规则见 `architecture.md` 第 4 节，含跨类召回的产品数和 Units 怎么算），按“服装 > 纺织玩具 > 家纺”的优先级判定；跨类的（如“睡袋式睡衣”）按法规口径归（儿童睡衣法规管的归服装）。
5. **人工覆盖表**：关键词判不准的，在 `overrides` 里按召回编号写明类目和理由，覆盖表进复核。

### 2.2 服装

- **收**：pajama、sleepwear、nightgown、robe、loungewear、sleep sack / wearable blanket（受儿童睡衣法规管时）、hoodie、sweatshirt、jacket、coat、outerwear、sweater、cardigan、shirt、dress、skirt、pants、leggings、shorts、swimsuit、bodysuit、onesie、romper、costume、hat、scarf、gloves、socks、bib（布质）。
- **类别 ID 辅助**：旧类别 1887 Clothing (Children)、67595 Nightwear、67596 Outerwear；新类别 19 Clothing、123 Nightwear。
- **排除**：鞋类（D-04）、头盔、护具。服装套装里的首饰配件收（同上）。
- **抽样核对**：

| 召回 | 日期 | 产品 / 危害（接口原文摘要） | 判定 |
|---|---|---|---|
| 27147 | 2026-12-17 | 儿童睡衣套装，违反儿童睡衣燃烧性强制标准；Type = Nightwear，CategoryID = 123 | 收，服装 |
| 26724 | 2026-08-27 | 童装带拉绳，缠绕危险；Type = Clothing，CategoryID = 19 | 收，服装 |
| 26625 | 2026-07-16 | 女装毛衣，违反服装纺织品燃烧性强制标准（成人服装） | 收，服装 |
| 23052 | 2022-11-23 | 童装套装，印花油墨含铅超标 | 收，服装 |
| 23048 | 2022-11-17 | 婴儿连脚睡衣，内有小段金属丝，刺伤/割伤危险 | 收，服装 |
| 14007 | 2013-10-29 | 婴儿睡袋（wearable blanket）拉链头脱落；Type = Nightwear | 收，服装（标题有 blanket，但按类别和法规口径归服装） |
| 24004 | 2023-10-05 | 儿童 blanket sleepers 和睡袍，违反燃烧性标准 | 收，服装（标题含 blanket，要防止被家纺关键词误收） |
| 19034 | 2018-11-08 | 女童服装套装，配套项链吊坠含铅 | 收，服装；缺陷归“铅含量”（2020 年前，不在第一批年份内） |

### 2.3 纺织类玩具（textile-based toys）

- **收**：plush、stuffed、soft toy、cloth/fabric doll、doll clothing、cloth book / plush book、fabric/sensory toy、plush rattle、puppet（布质）。
- **类别 ID 辅助**：旧类别 2182 Toy Animals Stuffed/Not Stuffed、68382 Dolls or Plush Toys or Action Figures；2191 Toy Dolls & Accessories、2198 Toy Miscellaneous 要加关键词确认（里面有很多非纺织玩具）。
- **排除**：硬质塑料、木质、金属为主体的玩具；骑乘类（rocker、ride-on）；带液体的挤压玩具；毛绒外皮只是装饰的电子产品（缺陷为电池、电路时）。
- **抽样核对**：

| 召回 | 日期 | 产品 / 危害 | 判定 |
|---|---|---|---|
| 9784 | 2023-12-07 | 毛绒公牛玩具，眼睛会断开，窒息危险 | 收，纺织玩具 |
| 10475 | 2025-11-06 | 毛绒羊驼，三岁以下用，眼睛会脱落，违反小零件禁令 | 收，纺织玩具 |
| 2665 | 2004-08-06 | 毛绒玩具接缝会撕开，露出塑料颗粒 | 收，纺织玩具 |
| 2666 | 2004-08-06 | 毛绒玩具填充物里有缝针针尖 | 收，纺织玩具 |
| 9311 | 2022-06-02 | 毛绒促销鸭子，邻苯和铅超标 | 收，纺织玩具 |
| 09059 | 2008-12-03 | 娃娃衣服套装，睡裤表面涂料含铅；Type = Toy Dolls & Accessories | 收，纺织玩具 |
| 4576 | 2008-03-27 | 毛绒暖手熊，微波加热的发热包过热起火；Type = Heating Pads | 收，纺织玩具；缺陷归“过热/起火” |
| 10039 | 2024-08-22 | 挤压毛绒球，内含液体和亮片的薄膜破裂 | 排除（主体是液体薄膜，不是纺织失效） |
| 4259 | 2008-03-27 | 毛绒摇马，底座不稳跌落 | 排除（骑乘结构） |
| 10585 | 2026-01-29 | 标题是毛绒玩具，链接和描述是泳池 | 数据问题，先标出，按链接内容排除 |
| 10282 | 2025-05-22 | 毛绒包拉链头脱落 | 收（D-04）；毛绒包归纺织玩具，普通布包归服装配饰 |

### 2.4 家纺

- **收**：blanket、throw、comforter、duvet、quilt、sheet、pillow、pillowcase、mattress pad / protector（纺织面层）、towel、curtain、rug、bath mat、crib bumper、baby blanket、swaddle、weighted blanket、sleeping bag、pet bed、electric / heated blanket、heating pad、sauna blanket（D-04、D-08；电热毯、加热垫、桑拿毯单列为“电热家纺”子类目）。
- **类别 ID 辅助**：旧类别 1851 Blankets、1867 Bumper Pads。
- **排除**：床垫本体、软体家具；婴儿躺椅（D-04）。类别 1923 Electric Blankets/Warmers、215 Electric Heating Pads 改为辅助收录。
- **抽样核对**：

| 召回 | 日期 | 产品 / 危害 | 判定 |
|---|---|---|---|
| 23018 | 2022-10-20 | 婴儿毯，织线会松脱，窒息、缠绕、勒颈危险 | 收，家纺 |
| 18080 | 2018-01-18 | 羽绒被（comforter）可能带霉菌 | 收，家纺 |
| 23078 | 2022-12-22 | 儿童加重毯，孩子拉开拉链钻进去会窒息，报告 2 例死亡 | 收，家纺（缺陷属设计类，现有分类覆盖不到） |
| 26169 | 2026-01-08 | 编织床围，违反联邦床围禁令，窒息危险 | 收，家纺（同上） |
| 13204 | 2013-05-29 | 床围装饰线迹松开，缠绕危险；Type = Bumper Pads | 收，家纺 |
| 19758 | 2019-07-09 | 安抚毯上的按扣脱落 | 收，家纺 |
| 08275 | 2008-05-20 | 儿童毯缎边松脱，勒颈危险 | 收，家纺 |
| 26778 | 2026-09-17 | 电热毯和加热垫过热；Type = Electric Heating Pads | 收，家纺；缺陷归“过热/起火”，算进总数 |
| 26511 | 2026-05-28 | 桑拿毯过热 | 收，家纺 · 电热家纺子类目 |
| 15113 | 2015-04-16 | 感官布毯，丝带里的铁丝外露割伤；Type = Toy Miscellaneous | 归纺织玩具（类别是玩具） |
| 25473 | 2025-09-18 | 婴儿躺椅和床围，违反婴儿睡眠产品标准和床围禁令 | 收（召回里含床围），只按床围部分归类；躺椅不收 |

---

## 3. 缺陷分类表（第 3 版：以下对照表留作将来联动的初稿；第 4.1 版：D-25 起联动对象改为 us-reg-monitor，本表只作历史参考。构建阶段的分类见 `architecture.md` 3.3）

### 3.1 做法

- 看板有自己的一层“缺陷类型”（下表左列，英文 id 供程序用），每个缺陷类型对到 0 到多个案例库 failureMode（用案例库 `registry/taxonomy.json` 的确切 id）。
- 归类规则写在一张规则表里：按 `Hazards.Name` 和 `Description` 的关键词与法规引用归类；一条召回可以有多个缺陷类型（例如“拉绳 + 铅”）。
- 规则判不出的记为 `unclassified`，不计入统计，在看板“待归类”里列出，并让每日更新开 issue。
- 法规引用对到案例库 `registry/regulations.json` 的 id。

### 3.2 对照表

| 缺陷类型 id | 中文 | 召回里的典型说法（来自抽样） | failureModes | 案例 | 工厂 SOP / 程序 | 法规 id |
|---|---|---|---|---|---|---|
| sleepwear-flammability | 儿童睡衣燃烧性不合格 | “violate the mandatory flammability standard for children's sleepwear” | `flammability`、`regulatory-children` | HT-002（只有窗帘 NFPA 701，没有睡衣案例） | SOP-F07、SOP-F16、SOP-F14、SOP-F17、SOP-F18 | CFR-16-1615-1616 |
| apparel-flammability | 服装纺织品燃烧性不合格 | “violate the mandatory standard for clothing textiles” | `flammability` | HT-002 | SOP-F07、SOP-F16、SOP-IQC | CFR-16-1610 |
| drawstring | 儿童上衣拉绳 | “drawstrings … strangulation / entrapment hazard”，“Violates Federal Rule for Children's Upper Outerwear” | `regulatory-children` | APP-002 | SOP-F07、SOP-DFQ、SOP-F06、SOP-F19 | CFR-16-1120 |
| small-parts-detach | 附件脱落 / 小零件窒息（眼睛、按扣、拉链头、绒球、装饰） | “eyes can detach”，“zipper pull tabs and sliders can detach”，“snaps can detach” | `attachment-strength`、`regulatory-children` | RM-002、RM-010 | SOP-F10、SOP-F12、SOP-F14、SOP-F15 | CFR-16-1501 |
| seam-opening-fill | 接缝开裂、填充物或颗粒外露 | “seams can tear open and expose small plastic pellets” | `seam-failure`、`fill-migration` | HT-022、APP-001、APP-005、APP-015、RM-011；HT-008 | SOP-F12、SOP-F14 | CFR-16-1501（三岁以下时） |
| needle-metal | 断针、针尖、金属丝等异物 | “tips of sewing needles … in the stuffing”，“small metal wire pieces” | `foreign-object` | SYS-006、RM-007 | SOP-F13、SOP-F12、SOP-F14 | — |
| lead | 铅含量 / 铅漆超标 | “textile ink … contains levels of lead”，“buttons … contain levels of lead” | `regulatory-children`（`chemical-residue` 只在化学品管理角度引用） | APP-002 | SOP-F04、SOP-F10、SOP-F16、SOP-F24 | CPSIA-101-LEAD |
| phthalates | 邻苯超标 | “phthalates that exceed the federal …” | `regulatory-children` | — | SOP-F04、SOP-F16 | CFR-16-1307 |
| sharp-wire | 内部铁丝或利边外露割伤 | “wire-edged ribbon … can become exposed”，“metal wire … can become exposed” | `foreign-object`（部分覆盖，见 3.3） | — | SOP-F07、SOP-F10 | — |
| microbial | 霉菌、微生物 | “Mold can be present” | `microbial` | HT-004 | SOP-F23、SOP-F10 | — |
| loose-thread-entangle | 线头、缝线、织线松脱造成缠绕或勒颈 | “threads … can come loose”，“decorative stitching … can loosen” | 部分 `seam-failure`；**现有分类覆盖不到**，见 3.3 | — | SOP-F12、SOP-F14 | — |
| cord-length | 非服装产品的绳带过长（床围、玩具） | “strings on the crib bumper exceed a safe length” | **覆盖不到** | — | SOP-F07、SOP-DFQ | — |
| suffocation-design | 窒息 / 闷堵设计（加重毯、床围禁令、婴儿睡眠产品） | “can become entrapped by unzipping and entering the blanket”，“violate the federal crib bumper ban” | **覆盖不到** | — | SOP-DFQ、SOP-F07 | **regulations.json 里没有**（召回原文称 “Federal Crib Bumper Ban”、“Federal Standard for Infant Sleep Products”） |
| labeling | 标签、警示或追踪标识缺失 | 抽样里还没见到，第一批全量后确认 | `regulatory-children`、`traceability` | SYS-005、SYS-012 | SOP-F17、SOP-F18 | CFR-16-1615-1616（紧身服标签）；CPSC-CERT-EFILING |
| electrical-heat | 电气、电池、发热 | “can overheat, posing fire and burn hazards” | 案例库暂无，**待补**（见 3.3 第 7 项） | — | 待补（电热纺织品的控制点） | 待补 |
| non-textile-other | 其他非纺织（结构跌落、首饰、液体、磁铁） | “base of the rocker can become unstable” | 案例库暂无，按出现频次决定是否补 | — | — | — |
| unclassified | 待归类 | — | — | — | — | — |

所有召回都另挂两个过程类 failureMode 作为“召回响应”的参照：`traceability`（SYS-005、SYS-012）、`supplier-governance`；对应程序 SOP-RCL、SOP-COMPLIANCE、SOP-F18、SOP-F19。法规 id CPSA-15B（重大产品危害报告义务）作为所有召回的背景法规。

SOP 对应先按标题和关键词检索定的（例如“拉绳”出现在 SOP-COMPLIANCE、SOP-DFQ、SOP-F04、SOP-F06、SOP-F07、SOP-F19；“断针”在 SOP-F13 等），第一批写代码前逐份核对到具体控制点。

### 3.3 现有分类覆盖不到的

1. **窒息 / 闷堵设计**（加重毯钻入、床围、婴儿躺椅）：案例库没有“产品设计危害”这类失效模式；`regulations.json` 也没有床围禁令和婴儿睡眠产品标准。
2. **线头 / 缝线松脱缠绕**：`seam-failure` 讲的是接缝强度，不讲松脱线头对婴幼儿的缠绕；`lint-shedding` 讲落絮。两者都不准。
3. **非服装绳带长度**：`regulatory-children` 的备注只提到儿童上身外衣拉绳。
4. **内部铁丝 / 利边外露**：`foreign-object` 讲的是生产中混入的异物，设计上就有的铁丝外露不完全是一回事；法规侧（尖点、利边）`regulations.json` 也没有条目。
5. **玩具**：案例库领域只有服装、家纺、原料与辅料、体系与供应链四个，没有玩具；毛绒玩具的眼睛脱落、接缝开裂能借 `attachment-strength`、`seam-failure`，但没有玩具案例，ASTM F963 也不在法规登记里。
6. **儿童睡衣燃烧性没有案例**：`flammability` 只挂了 HT-002（窗帘）。从抽样看，儿童睡衣燃烧性是三类里最多的召回原因之一，这是案例库最值得补的缺口。
7. **电热纺织品过热**（电热毯、加热垫、桑拿毯）：D-05 定算进总数、由我们补。在 cpsc-cases 词表里建“电热过热”机理，只用于带电热元件的纺织品（电热家纺子类目）；其他非纺织机理（电池、磁铁、结构）先只在看板计数，2020 年起的全量数据出来后按频次再定。

D-06 定这些缺口由我们继续补。第 3 版起，cpsc-cases 在自己的词表里为每一块建机理级 id（见 `architecture.md` 3.3），构建阶段不改案例库；这些缺口原先留作将来联动时案例库那边的参考（D-25 起案例库不再是联动对象）。

---

## 4. 看板内容

### 4.1 页面（第 4 版：页面清单和计数口径以 `architecture.md` 3.7 和第 4 节为准；数字都是召回次数，不是发生率）

1. **总览**：所选年份范围内三类召回总数、各类目数量、前 5 个缺陷类型、最近 10 条召回。显示数据截至日期和来源说明。
2. **年份 × 类目 × 缺陷**：
   - 按年份的柱形图：类目用堆叠（类目互斥）；缺陷类型用分面小图或折线，不堆叠（一条召回可计入多个缺陷类型，见 `architecture.md` 第 4 节）。
   - 类目 × 缺陷类型的计数表，点格子进入召回列表。
   - 日历年 / 财年切换。
3. **召回列表**：可按类目、缺陷类型、年份、产地、处置方式筛选和搜索；每行显示召回编号、日期、公司名、产品、缺陷类型、数量（Units），**召回编号链接到 CPSC 官方公告页**。
4. **缺陷类型页**（第 3 版改为风险卡页，见 `architecture.md` 3.4，不链案例库）：定义、归类规则（用什么词判定）、历年数量、适用法规和测试方法、预防环节（推断）、典型召回。
5. **口径与数据质量**：筛选规则、排除规则、人工覆盖表、待归类清单、数据问题清单（标题链接不符等）、来源登记表。

### 4.2 每条召回存的字段

召回编号、RecallID、日期、标题、官方链接、类目、缺陷类型（可多个）、归类依据（命中的关键词或覆盖表行）、产品名、数量、产地、处置方式、是否有伤害报告、公司名（制造商 / 进口商 / 经销商 / 零售商）、LastPublishDate、取数日期。

### 4.3 来源登记

沿用 us-childrens-sleepwear-compliance 的来源登记表格式（ID / 等级 / 标题 / 链接 / 访问日期 / 条款号 / 原句摘录 / 备注），登记：接口指南、data.gov 数据集页、各法规原文（链接到 eCFR、govinfo 等官方页）。每条召回本身的来源就是它的 CPSC 公告链接，不再逐条登记。

---

## 5. 仓库放法

| | 新开公开仓库（建议） | 放进 textile-quality-cases |
|---|---|---|
| 定位 | 真实公开数据，写公司名 | 案例库 CLAUDE.md 写明“全部案例是虚构的示例案例”，真实召回数据放进去定位冲突 |
| 更新节奏 | 每天自动更新，数据提交不打扰别的内容 | 每次数据提交都会触发案例库的 validate 工作流并重新部署 Pages（Pages 从 main 根目录部署），提交历史被数据刷屏 |
| 校验 | 可以写针对召回数据的校验 | 要改案例库的校验器和构建脚本，按案例库规则属于大改 |
| 审批 | 数据刷新可以设成自动；规则改动走你的分批流程 | 案例库改注册表结构、approved 文档都要库主同意，自动更新和这条规则冲突 |
| 互链 | 要跨仓库：构建时读取案例库 main 上的 `registry/taxonomy.json`、`regulations.json`，校验看板用到的每个 id 都存在；链接用案例库 Pages 地址 | 同仓库内互链最省事 |
| 风险 | 案例库改了 id，看板构建会报错（这正是想要的提醒） | — |

**已定**：新开公开仓库 `cpsc-cases`，零第三方依赖的静态站。构建阶段不做上表“互链”一行说的跨仓库读取和校验，也不改案例库；联动口子见 `architecture.md` 第 6 节；联动对象由 D-25 改为只有 us-reg-monitor。

---

## 6. 自动更新（GitHub Actions）

### 6.1 工作流

1. **定时拉取**（每天一次，UTC 定时，另可手动触发；原始数据按 `architecture.md` 3.2 存成记录级变更日志 + 月度全量快照）：
   - 增量：用 `LastPublishDateStart` 取最近 14 天发布或改过的记录，合并进本地数据。
   - 每周一次全量：按年份分段（`RecallDateStart` / `RecallDateEnd`）重拉全部年份，防止漏掉改动和删除。分段是为了避免单次返回过大。
2. **筛选和归类**：按第 2、3 节规则生成 `data/recalls.json` 和统计文件。
3. **校验和隔离**：全部校验项见 `architecture.md` 3.6；自动提交前的 5 个隔离条件见 3.6.3（任一触发就不提交、不部署，开 issue 等人工确认）；待归类记录只更新同一个 issue，不重复开（3.6.3）。
4. **部署**：用 GitHub Pages 的 Actions 部署方式发布静态站。

### 6.2 数据怎么进仓库（D-03：方案 A，加 R-01 的隔离条件）

- **方案 A（建议）**：校验通过就由工作流把数据文件直接提交到 main（提交信息写“数据更新 日期 + 新增条数”），然后部署。只动 `data/` 目录。归类规则、关键词表、覆盖表、页面代码的改动仍然走你的分批流程（新分支 → 检查 → 独立复核 → 问你 → 合并）。
- **方案 B**：工作流每周开一个数据 PR，你合并后部署。最稳，但每周要你点一次。
- **方案 C**：数据不提交，每次部署时现拉现建。仓库最干净，但没有历史快照，接口出问题时无法回看。

### 6.3 环境注意

- GitHub 托管的运行器访问 saferproducts.gov 不受本会话代理影响。
- 但以后写代码的会话如果要在云端直接测试拉取，需要你在会话的网络设置里放行 `www.saferproducts.gov` 和 `www.cpsc.gov`（本会话直连这两个域名都被拦截，只能用网页抓取工具读）。

---

## 7. 还需要决策人定的事（第 4 版）

没有。开工时需要 JAX 做一件操作：在 GitHub 上建 `SAPPORORONIN/cpsc-cases` 公开仓库（或让我们建），并把它加到这个频道的设置里。

## 8. 查不到或打不开的资料

| 网址 | 状况 |
|---|---|
| https://www.cpsc.gov/Recalls/CPSC-Recalls-Application-Program-Interface-API-Information | **已解决**：JAX 2026-12-25 下载了 PDF，内容已写进 1.1 和 1.4 |
| https://www.saferproducts.gov/RestWebServices/Recall 、https://www.cpsc.gov | 本会话直连被代理拦截（403），只能用网页抓取工具读。GitHub Actions 不受影响；第一批如果要在云端直接测试拉取，需要你在会话网络设置里放行这两个域名 |
| 接口指南 PDF（1.1 的链接） | 读到的是 2026-12-24 取回的存档副本（Version 1.4，2018-09-17）。API 说明页的封面缩略图看不清版本号；第一批从 API 说明页的链接再取一次 |

## 8a. 来源登记（第一批开仓时按 us-childrens-sleepwear-compliance 的格式写进 `sources.md`）

| ID | 等级 | 标题 | 链接 | 访问日期 | 备注 |
|---|---|---|---|---|---|
| SR-01 | A-指引 | CPSC Recalls Retrieval Web Services Programmers Guide, Version 1.4（2018-09-17） | https://www.cpsc.gov/s3fs-public/RecallRetrievalWebServicesProgrammersGuide20180917.pdf | 2026-12-25 | 经网页抓取工具读到 2026-12-24 取回的存档副本 |
| SR-02 | A-指引 | CPSC Recalls Application Program Interface (API) Information | https://www.cpsc.gov/Recalls/CPSC-Recalls-Application-Program-Interface-API-Information | 2026-12-25 | JAX 打印的 PDF（09:39）；未写更新频率和使用条款 |
| SR-03 | B | data.gov：Recalls API 数据集登记 | https://catalog-beta.data.gov/dataset/recalls-api | 2026-12-25 | 许可：公有领域标记；时间覆盖和更新频率未填 |
| R-01 | 评审 | MUSE 对本方案的修订意见（JAX 2026-12-25 02:01Z 转来） | — | 2026-12-25 | 评审意见，不是决定；处理情况见 `docs/decisions.md` |
| SR-04 | A-指引 | CPSC 召回接口（数据本身） | https://www.saferproducts.gov/RestWebServices/Recall | 每次拉取的日期 | 每条召回的出处是它自己的 cpsc.gov 公告链接 |

## 9. 本方案依据的官方页面（访问日期 2026-12-25）

- CPSC 接口指南：https://www.cpsc.gov/s3fs-public/RecallRetrievalWebServicesProgrammersGuide20180917.pdf
- data.gov 数据集页：https://catalog-beta.data.gov/dataset/recalls-api
- 接口实际调用（示例）：`https://www.saferproducts.gov/RestWebServices/Recall?format=json&RecallTitle=sleepwear`；同样方式查询了 drawstring、plush、blanket、comforter、bumper、pajama（2022 年前）、Clothing Textiles、lead + clothing、`RecallDateEnd=1975-12-31`、`RecallDateEnd=1990-12-31`
- 召回公告页示例：https://www.cpsc.gov/Recalls/2026/Madewell-Recalls-Womens-Sweaters-Due-to-Risk-of-Serious-Injury-or-Death-from-Burn-Hazard-Violate-Mandatory-Standard-for-Clothing-Textiles
- 案例库（只读）：https://github.com/SAPPORORONIN/textile-quality-cases （main `07c55fc`）：`registry/taxonomy.json`、`registry/defect-map.json`、`registry/regulations.json`、`cases/*/case.json`、`sops/`、`.github/workflows/validate.yml`
- 来源登记格式参考：https://github.com/SAPPORORONIN/us-childrens-sleepwear-compliance `kb/sources.md`
