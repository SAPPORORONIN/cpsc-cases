# 第 1a 批全量分布报告

> 由 `scripts/report.py` 从 CPSC 官方召回接口的原始返回自动生成，不手改。所有数字都是**召回记录条数**，不是发生率；1a 不做筛选和归类，关键词命中只用来描述数据、给 1b 校准词表。

## 1. 概况

- 最近一次全量取数：2026-12-25T02:12:37Z（UTC），来源 `https://www.saferproducts.gov/RestWebServices/Recall`，按 `RecallDateStart`/`RecallDateEnd` 逐年分段拉取
- 全接口记录数（全部年份，按 RecallID 去重）：**10144**；接口返回条目 10144；分段重叠且内容不同的记录 0 条
- 不带日期条件的整表查询返回 10144 条；逐年分段没拉到、靠整表补上的 0 条
- 2020-01-01 起的记录（本项目范围，未筛类目）：**2393** 条，召回日期从 2020-01-09 到 2026-12-17

## 2. 全接口各年记录数（全部年份，按分段查询的召回日期年份）

| 年代 | 条数 |
|---|---|
| 1970s | 174 |
| 1980s | 404 |
| 1990s | 1134 |
| 2000s | 3054 |
| 2010s | 2985 |
| 2020s | 2393 |

2015 年起逐年：2015 年 305，2016 年 330，2017 年 280，2018 年 258，2019 年 241，2020 年 257，2021 年 219，2022 年 292，2023 年 324，2024 年 305，2025 年 420，2026 年 576

## 3. 2020 年起：年份、编号前缀、链接年份

| 日历年 | 条数 |
|---|---|
| 2020 | 257 |
| 2021 | 219 |
| 2022 | 292 |
| 2023 | 324 |
| 2024 | 305 |
| 2025 | 420 |
| 2026 | 576 |

召回编号前两位（推断为财年）：20：191，21：239，22：260，23：315，24：333，25：355，26：583，27：117

- **财年推断核对**：按“10 月 1 日起算下一财年”从召回日期算出的财年后两位，和召回编号前两位一致的 2393/2393（100.0%）；和链接里 `/Recalls/YYYY/` 的年份一致的 2393/2393（100.0%）。不一致的列在第 12 节。
- 召回日期星期分布：周一 9，周二 25，周三 313，周四 2029，周五 17，周六 0，周日 0

## 4. 字段完整度（2020 年起，按年，有值的记录占比）

| 字段 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 合计 |
|---|---|---|---|---|---|---|---|---|
| Title | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| Description | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| URL | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| ConsumerContact | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| LastPublishDate | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| SoldAtLabel | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| Products ≥1 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| Products.Name | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| Products.Type | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 30.9% | 7.4% |
| Products.CategoryID | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 30.9% | 7.4% |
| Products.NumberOfUnits | 100.0% | 100.0% | 99.7% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| Hazards.Name | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 99.5% | 100.0% | 99.9% |
| Hazards.HazardType | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| Remedies | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 99.8% | 100.0% |
| RemedyOptions | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| Injuries | 100.0% | 99.5% | 100.0% | 99.7% | 100.0% | 100.0% | 99.8% | 99.9% |
| Manufacturers | 44.4% | 33.8% | 31.8% | 36.1% | 30.2% | 27.6% | 20.3% | 30.2% |
| Importers | 61.5% | 71.7% | 67.8% | 62.3% | 65.2% | 51.0% | 50.3% | 59.3% |
| Distributors | 16.7% | 12.8% | 15.8% | 19.1% | 18.0% | 36.9% | 34.7% | 24.6% |
| Retailers | 100.0% | 100.0% | 100.0% | 99.7% | 100.0% | 100.0% | 100.0% | 100.0% |
| ManufacturerCountries | 100.0% | 98.6% | 100.0% | 99.1% | 99.7% | 100.0% | 99.3% | 99.5% |

## 5. 产品类别字段（Products.Type / CategoryID）

- **2020**：没有类别值
- **2021**：没有类别值
- **2022**：没有类别值
- **2023**：没有类别值
- **2024**：没有类别值
- **2025**：没有类别值
- **2026**（有类别的产品行 178）：Toys（1386）10；Desks, Dressers, Chests, Bureaus, or Buffets（237）9；Adult Bed Rails（1791）6；Adapter/Power Supply/Charger/Battery（1808）5；Bicycles & Accessories（1850）5；Headgear or Helmets（1342）5；Lights & Accessories（2029）5；All Terrain Vehicles (ATVs)（1817）4；Mattresses, Not Otherwise Specified（1182）4；Nightwear（123）4；Pressure Washers（2080）4；Squeeze or Squeaker Toys（831）4

方案里列为辅助口径的类别值在 2020 年起出现的产品行数：Nightwear 4，Clothing 1，Electric Heating Pads 1，Electric Blankets/Warmers 3，Toy Miscellaneous 1
；2020 年起最早带类别的召回日期 2026-08-27。

## 6. 标题里的危害说法（“Due to … Hazard”）

- 标题含 “Due to” 的 2369/2393（99.0%）；标题带 “(Recall Alert)” 的 381 条（统计短语时去掉了这个标记）。
- “Hazard(s)” 前面的危害词（一条标题可含多个，按记录计）：

| 危害词 | 条数 |
|---|---|
| fire | 443 |
| burn | 362 |
| fall | 271 |
| injury | 262 |
| entrapment | 174 |
| crash | 138 |
| laceration | 130 |
| choking | 125 |
| tip-over | 79 |
| ingestion | 67 |
| shock | 61 |
| drowning | 41 |
| suffocation | 37 |
| electrocution | 35 |
| impact | 32 |
| strangulation | 28 |
| poisoning | 22 |
| entanglement | 17 |
| explosion | 10 |
| asphyxiation | 9 |
| crush | 9 |
| amputation | 8 |
| asphyxia | 8 |
| collision | 6 |
| crushing | 5 |
| overheating | 5 |
| risk | 5 |
| monoxide | 4 |
| projectile | 4 |
| irritation | 3 |
| puncture | 3 |
| act | 2 |
| chemical | 2 |
| jetting | 2 |
| obstruction | 2 |
| scald | 2 |
| and | 1 |
| exposure | 1 |
| leak | 1 |
| over | 1 |

- 完整 “Due to …” 短语共 492 种，前 30：

  - 214 × fire hazard
  - 111 × fall hazard
  - 93 × fire and burn hazards
  - 84 × choking hazard
  - 81 × injury hazard
  - 74 × burn hazard
  - 68 × laceration hazard
  - 59 × crash hazard
  - 54 × fall and injury hazards
  - 53 × failure to meet child resistant packaging requirement
  - 52 × risk of serious injury or death from battery ingestion
  - 40 × risk of serious injury or death from tip-over and entrapment hazards
  - 39 × violation of federal flammability standards and burn hazard
  - 32 × risk of head injury
  - 29 × crash and injury hazards
  - 27 × risk of serious injury or death from entrapment and asphyxiation
  - 26 × risk of serious injury or death from child poisoning
  - 25 × tip-over and entrapment hazards
  - 24 × risk of serious injury or death from magnet ingestion
  - 23 × risk of serious injury or death from fall hazard
  - 22 × impact injury hazard
  - 22 × ingestion hazard
  - 21 × risk of serious injury or death from choking hazard
  - 19 × risk of serious injury or death from fire and burn hazards
  - 18 × risk of serious injury or death from fire hazard
  - 18 × violation of federal lead content ban
  - 17 × drowning hazard
  - 17 × risk of serious injury or death from choking
  - 16 × burn and fire hazards
  - 16 × risk of serious injury or death from head injury

## 7. 法规说法（“Violate …”等）

- 标题里有违规说法的 830/2393（34.7%）；危害描述或产品描述里有的 711/2393（29.7%）。
- 标题里的违规说法，前 30：

  - 53 × failure to meet child resistant packaging requirement
  - 42 × violate mandatory standard for toys
  - 35 × violation of federal flammability standards and burn hazard
  - 25 × violates mandatory standard for toys
  - 24 × violates mandatory standard for clothing storage units
  - 21 × violate mandatory standard for clothing storage units
  - 19 × violate mandatory standard for adult portable bed rails
  - 19 × violates mandatory standard for child-resistant packaging
  - 18 × violation of federal lead content ban
  - 12 × violation of federal flammability regulations
  - 12 × violation of federal flammability standard and burn hazard
  - 11 × violates mandatory standard for adult portable bed rails
  - 11 × violates mandatory standard for bicycle helmets
  - 10 × failure to meet child resistant packaging requirements
  - 10 × violates mandatory standard for infant sleep products
  - 9 × violation of federal flammability standard
  - 9 × violation of federal flammability standards
  - 9 × violation of the virginia graeme baker pool and spa safety act
  - 8 × violate mandatory standard for consumer products with button cell batteries
  - 8 × violates mandatory standard for consumer products with button cell batteries
  - 8 × violation of federal regulations for window coverings
  - 7 × violate mandatory standard for child-resistant packaging
  - 7 × violate mandatory standard for mattress flammability
  - 7 × violates mandatory standard for consumer products with coin batteries
  - 7 × violation of the federal lead paint ban
  - 6 × failure to meet child-resistant packaging requirement
  - 6 × violate mandatory standard for bicycle helmets
  - 6 × violate virginia graeme baker pool & spa safety act
  - 6 × violates mandatory standard for gates and enclosures
  - 6 × violates virginia graeme baker pool & spa safety act

- 危害描述 / 描述里的违规说法，前 20（原文句子较长，截到分号前）：

  - 26 × fail to meet the federal flammability standards for children's sleepwear, posing a risk of burn injuries to children
  - 18 × violate the mandatory standard as required by the sturdy act
  - 13 × violate the mandatory safety standards as required by the sturdy act
  - 12 × fail to meet flammability standards for children's sleepwear, posing a risk of burn injuries to children
  - 9 × fails to meet the federal flammability standards for children's sleepwear, posing a risk of burn injuries to children
  - 9 × violate the mandatory flammability standard for mattresses, posing a risk of serious injury or death from fire
  - 9 × violate the mandatory safety standard as required by the sturdy act
  - 8 × fail to meet the flammability standards for children's sleepwear, posing a risk of burn injuries to children
  - 8 × violate the mandatory standard for adult portable bed rails because users can become entrapped within the bed rail or between the bed rail and the side of the m
  - 6 × fail to meet the mandatory federal flammability standard for mattresses, posing a fire hazard
  - 6 × violate the flammability regulations for children's sleepwear, posing a risk of burn injuries to children
  - 6 × violate the mandatory standard for adult portable bed rails because when the bed rails are attached to a bed, users can become entrapped within the bed rail or 
  - 5 × violate the entrapment protection standards of the virginia graeme baker pool and spa safety act (vgba), posing entrapment and drowning hazards to swimmers and 
  - 5 × violate the flammability standards for children's sleepwear, posing a risk of burn injuries to children
  - 4 × do not comply with the performance requirements of the u.s. voluntary industry standard (astm f2057-19)
  - 4 × do not comply with the u.s. cpsc federal safety standard for bicycle helmets, posing a risk of head injury
  - 4 × fail to meet the federal safety standard for infant bath seats, including requirements for stability and leg openings, and can tip over while in use, posing a d
  - 4 × violate the mandatory safety standard for bicycle helmets because the helmets do not comply with the impact attenuation, positional stability, labeling and cert
  - 4 × violate the mandatory safety standard for infant sleep products. the sides are too low to contain an infant and the enclosed openings at the foot of the lounger
  - 4 × violate the mandatory standard for infant bath seats because they are unstable and can tip over while in use, posing a risk of serious injury or death

## 8. 类目关键词命中分布（只是描述，不是筛选）

关键词取自 `docs/plan.md` 2.2–2.4 和 `docs/architecture.md` 3.6.2（见 `config/keywords-1a.json`），在标题、产品名、产品描述、召回描述四处做整词、不分大小写、可带复数的匹配。“任一处”是四处任一命中；“标题或产品名”更接近 1b 会用的强信号。

### apparel

| 关键词 | 标题 | 产品名 | 产品描述 | 召回描述 | 标题或产品名 | 任一处 |
|---|---|---|---|---|---|---|
| pajama | 45 | 49 | 0 | 57 | 49 | 57 |
| sleepwear | 47 | 14 | 0 | 20 | 47 | 51 |
| nightgown | 17 | 19 | 0 | 21 | 19 | 21 |
| robe | 23 | 23 | 0 | 27 | 23 | 27 |
| loungewear | 6 | 4 | 0 | 8 | 6 | 9 |
| sleep sack | 2 | 2 | 0 | 2 | 2 | 2 |
| hoodie | 4 | 4 | 0 | 7 | 4 | 7 |
| sweatshirt | 5 | 5 | 0 | 6 | 5 | 7 |
| jacket | 4 | 4 | 0 | 10 | 4 | 10 |
| coat | 0 | 0 | 0 | 4 | 0 | 4 |
| outerwear | 2 | 0 | 0 | 0 | 2 | 2 |
| sweater | 2 | 2 | 0 | 3 | 2 | 3 |
| cardigan | 0 | 1 | 0 | 1 | 1 | 1 |
| shirt | 1 | 0 | 0 | 19 | 1 | 20 |
| dress | 2 | 3 | 0 | 8 | 4 | 9 |
| skirt | 1 | 1 | 0 | 3 | 1 | 3 |
| pants | 6 | 7 | 0 | 29 | 7 | 29 |
| leggings | 0 | 0 | 0 | 1 | 0 | 1 |
| shorts | 2 | 3 | 0 | 14 | 3 | 14 |
| swimsuit | 1 | 1 | 0 | 1 | 1 | 1 |
| bodysuit | 0 | 0 | 0 | 1 | 0 | 1 |
| romper | 5 | 5 | 0 | 5 | 5 | 5 |
| costume | 2 | 2 | 0 | 2 | 2 | 2 |
| hat | 1 | 1 | 0 | 8 | 1 | 8 |
| scarf | 0 | 0 | 0 | 1 | 0 | 1 |
| gloves | 2 | 2 | 0 | 6 | 2 | 6 |
| socks | 4 | 4 | 0 | 5 | 4 | 5 |
| bib | 4 | 4 | 0 | 7 | 4 | 7 |
| clothing | 69 | 3 | 0 | 14 | 69 | 77 |
| garment | 4 | 6 | 0 | 40 | 6 | 40 |
| apparel | 7 | 0 | 0 | 3 | 7 | 7 |
| **本组合计（记录去重）** | | | | | **215** | **247** |

2020 年起一次都没命中：pyjama、wearable blanket、onesie

命中 5 条以上的关键词，后面紧跟的词（标题或产品名，按记录计，用来找误收）：

- pajama → pajama sets 25、pajama due 14、pajama recalled 6、pajama and 5
- sleepwear → sleepwear recalled 13、sleepwear due 3、sleepwear sets 3、sleepwear garments 2
- nightgown → nightgown recalled 12、nightgown due 2、nightgown sold 2
- robe → robe due 11、robe recalled 10、robe recall 1、robe sold 1
- loungewear → loungewear sets 5、loungewear due 2
- sweatshirt → sweatshirt and 3、sweatshirt with 2
- pants → pants due 3、pants and 1、pants sets 1、pants two-piece 1
- romper → romper due 4、romper and 1、romper two 1
- clothing → clothing storage 59、clothing recalls 2、clothing with 2、clothing company 1
- garment → garment steamers 4、garment recalled 1
- apparel → apparel recalls 2、apparel company 1、apparel due 1、apparel group 1

### textile_toy

| 关键词 | 标题 | 产品名 | 产品描述 | 召回描述 | 标题或产品名 | 任一处 |
|---|---|---|---|---|---|---|
| plush | 12 | 13 | 0 | 33 | 14 | 34 |
| stuffed | 1 | 1 | 0 | 5 | 1 | 5 |
| plush book | 0 | 0 | 0 | 1 | 0 | 1 |
| fabric book | 0 | 0 | 0 | 1 | 0 | 1 |
| sensory toy | 0 | 0 | 0 | 2 | 0 | 2 |
| plush rattle | 0 | 0 | 0 | 1 | 0 | 1 |
| **本组合计（记录去重）** | | | | | **15** | **39** |

2020 年起一次都没命中：soft toy、cloth doll、fabric doll、rag doll、doll clothing、doll clothes、cloth book、puppet

命中 5 条以上的关键词，后面紧跟的词（标题或产品名，按记录计，用来找误收）：

- plush → plush toys 5、plush toy 2、plush aflac 1、plush alpaca 1

### home_textile

| 关键词 | 标题 | 产品名 | 产品描述 | 召回描述 | 标题或产品名 | 任一处 |
|---|---|---|---|---|---|---|
| blanket | 14 | 14 | 0 | 15 | 14 | 15 |
| throw | 2 | 2 | 0 | 31 | 3 | 31 |
| quilt | 1 | 1 | 0 | 1 | 1 | 1 |
| sheet | 0 | 0 | 0 | 5 | 0 | 5 |
| pillow | 6 | 6 | 0 | 16 | 6 | 16 |
| mattress pad | 3 | 3 | 0 | 5 | 3 | 5 |
| towel | 1 | 1 | 0 | 1 | 1 | 1 |
| rug | 7 | 7 | 0 | 7 | 7 | 7 |
| crib bumper | 10 | 8 | 0 | 9 | 10 | 10 |
| bumper pad | 0 | 0 | 0 | 1 | 0 | 1 |
| baby blanket | 1 | 1 | 0 | 1 | 1 | 1 |
| weighted blanket | 2 | 2 | 0 | 2 | 2 | 2 |
| sleeping bag | 0 | 0 | 0 | 1 | 0 | 1 |
| electric blanket | 1 | 1 | 0 | 2 | 1 | 2 |
| heated blanket | 4 | 4 | 0 | 5 | 4 | 5 |
| heating pad | 1 | 1 | 0 | 2 | 1 | 2 |
| sauna blanket | 2 | 2 | 0 | 2 | 2 | 2 |
| **本组合计（记录去重）** | | | | | **42** | **88** |

2020 年起一次都没命中：comforter、duvet、pillowcase、mattress protector、curtain、bath mat、swaddle、pet bed

命中 5 条以上的关键词，后面紧跟的词（标题或产品名，按记录计，用来找误收）：

- blanket → blanket due 8、blanket recalled 3、blanket and 2、blanket sleepers 1
- pillow → pillow due 5、pillow and 2、pillow recalled 1
- rug → rug recalled 6、rug due 1
- crib bumper → crib bumper ban 8、crib bumper recalled 8、crib bumper due 2、crib bumper bedding 1

### excluded_edge

| 关键词 | 标题 | 产品名 | 产品描述 | 召回描述 | 标题或产品名 | 任一处 |
|---|---|---|---|---|---|---|
| shoe | 5 | 2 | 0 | 11 | 5 | 13 |
| boot | 10 | 10 | 0 | 15 | 10 | 15 |
| sandal | 4 | 4 | 0 | 5 | 4 | 5 |
| sneaker | 2 | 2 | 0 | 2 | 2 | 2 |
| slipper | 0 | 0 | 0 | 1 | 0 | 1 |
| lounger | 22 | 23 | 0 | 22 | 23 | 23 |
| helmet | 52 | 51 | 0 | 52 | 52 | 53 |
| rocker | 3 | 4 | 0 | 4 | 4 | 5 |
| ride-on | 7 | 7 | 0 | 7 | 8 | 8 |
| mattress | 43 | 43 | 0 | 54 | 43 | 54 |
| **本组合计（记录去重）** | | | | | **147** | **170** |

2020 年起一次都没命中：footwear、infant lounger

命中 5 条以上的关键词，后面紧跟的词（标题或产品名，按记录计，用来找误收）：

- shoe → shoe company 2、shoe due 2、shoe dryers 1、shoe in 1
- boot → boot due 8、boot model 2、boot and 1、boot keaven 1
- lounger → lounger recalled 12、lounger due 5、lounger and 2、lounger after 1
- helmet → helmet due 32、helmet recalled 16、helmet and 5、helmet containers 1
- ride-on → ride-on tonka 2、ride-on toys 2、ride-on mowers 1、ride-on racer 1
- mattress → mattress due 21、mattress recalled 19、mattress flammability 17、mattress pad 3

### broad_textile

| 关键词 | 标题 | 产品名 | 产品描述 | 召回描述 | 标题或产品名 | 任一处 |
|---|---|---|---|---|---|---|
| fabric | 13 | 14 | 0 | 138 | 14 | 138 |
| cotton | 5 | 7 | 0 | 78 | 8 | 79 |
| polyester | 0 | 0 | 0 | 62 | 0 | 62 |
| textile | 4 | 0 | 0 | 1 | 4 | 5 |
| sewn | 0 | 0 | 0 | 129 | 0 | 129 |
| stuffed | 1 | 1 | 0 | 5 | 1 | 5 |
| fleece | 3 | 3 | 0 | 14 | 3 | 14 |
| knit | 0 | 0 | 0 | 9 | 0 | 9 |
| **本组合计（记录去重）** | | | | | **30** | **310** |

命中 5 条以上的关键词，后面紧跟的词（标题或产品名，按记录计，用来找误收）：

- fabric → fabric dressers 7、fabric and 1、fabric conditioners 1、fabric drawer 1
- cotton → cotton mattress 3、cotton candy 1、cotton clothes 1、cotton on 1

### 组间重叠（标题或产品名命中，记录去重）

- apparel ∩ textile_toy：0
- apparel ∩ home_textile：1
- textile_toy ∩ home_textile：0
- 三组任一命中（标题或产品名）：271；其中同时命中排除边界词的：5

三组任一命中（标题或产品名）按年：2020 年 10，2021 年 21，2022 年 36，2023 年 44，2024 年 33，2025 年 61，2026 年 66

## 9. 数量（NumberOfUnits）、处置方式、产地、伤害报告

- NumberOfUnits 写法（按产品行）：About N 1690，About N（括号补充，如加拿大/墨西哥另售） 562，其他写法 102，N 34，N（括号补充） 4，空 1
- “其他写法”举例（前 12，原文）：
  - 2 × 'About 2.2 million'
  - 1 × '5.9 million'
  - 1 × '700 units'
  - 1 × 'About 1 million in the U.S. (In addition, about 693,000 were sold internationally)'
  - 1 × 'About 1,660 (In addition, about 206 were sold in Canada). The transceivers were recalled in 2023 for a different hazard'
  - 1 × 'About 1,700 (In addition, 90 units were sold in Canada) (Some of these vehicles were previously recalled in May 2021).'
  - 1 × 'About 1,800 bicycles and 182 stems (In addition, about 243 bicycles were sold in Canada)'
  - 1 × 'About 1,905,805 additional brushes (Conair previously recalled 1,719,995 grill brushes in July 2026 for a total of 3,625'
  - 1 × 'About 1,980 13-Drawer Dressers and 35 12-Drawer Dressers'
  - 1 × 'About 1.06 million'
  - 1 × 'About 1.1 million pairs of gloves'
  - 1 × 'About 1.3 million'
- 一条召回有多个产品行的 0/2393：每条召回只有一个产品行，Units 就是这一行的 NumberOfUnits，不用汇总。
- RemedyOptions：Refund 1380，Repair 694，Replace 486，Dispose 15，New Instructions 10，Inspect 4，Label 3，No Remedy Available 2，Consumers should immediately stop using the recalled boilers and contact NTI Boilers to arrange to have a certified technician install the repair at no cost to the consumer. Consumers who must continue using the boiler while awaiting repair should have working smoke and carbon monoxide alarms in their homes. 1，R 1
- 产地（ManufacturerCountries，按记录，前 15）：China 1504，United States 376，Vietnam 92，Taiwan 84，Mexico 62，India 48，Canada 33，Thailand 22，Japan 20，Indonesia 17，Malaysia 15，Cambodia 14，Italy 14，Austria 13，Turkey 13
- Injuries 有文字的 2390/2393（99.9%）；这一栏是叙述句（如“has received N reports …”），不是结构化计数，1b 若要统计伤害/死亡需另写解析规则。

## 10. LastPublishDate 和召回日期的关系

- 同一天 2037，1–30 天后 352，早于召回日期 4
- 增量拉取按 `LastPublishDateStart` 取最近 14 天；LastPublishDate 晚于召回日期的记录说明 CPSC 会事后改公告，所以每周还要全量重拉。

## 11. 原始字段名核对

- 2020 年起原始记录 2393 条的顶层字段：ConsumerContact、Description、Distributors、Hazards、Images、Importers、Inconjunctions、Injuries、LastPublishDate、ManufacturerCountries、Manufacturers、ProductUPCs、Products、RecallDate、RecallID、RecallNumber、Remedies、RemedyOptions、Retailers、SoldAtLabel、Title、URL
- 方案以外的新字段：无；有记录缺少的预期字段：无
- 集合子字段：Distributors: CompanyID/Name；Hazards: HazardType/HazardTypeID/Name；Images: Caption/URL；Importers: CompanyID/Name；Inconjunctions: URL；Injuries: Name；ManufacturerCountries: Country；Manufacturers: CompanyID/Name；ProductUPCs: UPC；Products: CategoryID/Description/Model/Name/NumberOfUnits/Type；Remedies: Name；RemedyOptions: Option；Retailers: CompanyID/Name

## 12. 数据问题清单（警告，不阻止上线；1b 归类以描述、危害和链接为准）

| 问题 | 条数 |
|---|---|
| LastPublishDate 早于召回日期 | 4 |
| RemedyOptions 里是长句而不是选项 | 1 |
| 标题与链接不符（“Due to”前的部分词重合 < 34%） | 5 |
| 没有危害描述 | 2 |
| 链接写法不统一（已统一） | 135 |
| 链接开头写错（已修正） | 2 |
| 链接指向另一条召回（按标题和链接的主体词判断） | 1 |
| 链接重复 | 2 |

### LastPublishDate 早于召回日期

- [22-093](https://www.cpsc.gov/Recalls/2022/Danby-Products-Recalls-Free-Standing-and-Slide-in-Electric-and-Gas-Ranges-Due-to-Tip-Over-Hazard-and-Risk-of-Burn-Injuries) 2022-03-09 RecallID 9255：2022-03-08 < 2022-03-09
- [22-094](https://www.cpsc.gov/Recalls/2022/Olight-Ecommerce-Technology-Recalls-Flashlights-Due-to-Burn-Hazard) 2022-03-09 RecallID 9256：2022-03-08 < 2022-03-09
- [22-095](https://www.cpsc.gov/Recalls/2022/Crate-and-Barrel-Recalls-Be-the-Band-Music-Sets-Due-to-Choking-and-Suffocation-Hazards) 2022-03-09 RecallID 9257：2022-03-08 < 2022-03-09
- [22-096](https://www.cpsc.gov/Recalls/2022/American-Honda-Recalls-Recreational-Off-Highway-Vehicles-ROVs-Due-to-Crash-and-Injury-Hazards) 2022-03-09 RecallID 9258：2022-03-08 < 2022-03-09

### RemedyOptions 里是长句而不是选项

- [25-326](https://www.cpsc.gov/Recalls/2025/NTI-Brand-Boilers-Recalled-Due-to-Fire-and-Carbon-Monoxide-CO-Poisoning-Hazards-and-Risk-of-Serious-Injury-or-Death-Made-by-NTI-Boilers) 2025-06-05 RecallID 10306：Consumers should immediately stop using the recalled boilers and contact NTI Boilers to arrange to have a certified tech

### 标题与链接不符（“Due to”前的部分词重合 < 34%）

- [25-236](https://www.cpsc.gov/Recalls/2025/Sondiko-Butane-Torches-Recalled-Due-to-Risk-of-Serious-Injury-or-Death-from-Burn-and-Fire-Hazards-Violation-of-Federal-Regulations-for-Multipurpose-Lighters-Sold-on-Amazon-by-Sondikodirt) 2025-04-24 RecallID 10250：重合 0%；标题：Huffy Recalls Children's Ride-On Tonka Dump Trucks Due to Fire and Burn Hazards Sondiko Butane Torches Recalled Due to Risk of Serious Injury or Death from Burn and Fire Hazards; Violation of
- [26-069](https://www.cpsc.gov/Recalls/2026/Criblike-Mattresses-Recalled-Due-to-Risk-of-Serious-Injury-or-Death-from-Entrapment-or-Suffocation-Violates-Mandatory-Standards-for-Mattresses-Sold-on-Amazon-by-Mengna) 2025-11-06 RecallID 10469：重合 17%；标题：F&F Fine Wines Recalls Kirkland Signature Valdobbiadene Prosecco Entrapment or Suffocation; Violates Mandatory Standards for Mattresses; Sold on Amazon by Mengna Criblike Mattresses Recalled
- [26-227](https://www.cpsc.gov/Recalls/2026/Sunneday-and-Blue-Bay-Above-Ground-Pools-48-Inches-and-Taller-Recalled-Due-to-Drowning-Hazard-Manufactured-by-Starmatrix-Group) 2026-01-29 RecallID 10585：重合 0%；标题：Hobby Lobby Recalls Giraffe and Llama Plush Toys with Clips Due to Drowning Hazard; Manufactured by Starmatrix Group Drowning Hazard; Manufactured by Starmatrix Group
- [26-554](https://www.cpsc.gov/Recalls/2026/The-Black-Sheep-Fam-Recalls-Childrens-Pajamas-Due-to-Risk-of-Serious-Injury-or-Death-from-Burn-Hazard-Violates-Mandatory-Flammability-Standards-for-Childrens-Sleepwear) 2026-06-11 RecallID 10818：重合 0%；标题：Arctic Zone Titan Pro Coolers Recalled Due to Risk of Serious Injury or Death from Burn Hazard; Violates Mandatory Flammability Standards for Children's Sleepwear
- [26-569](https://www.cpsc.gov/Recalls/2026/CooCooBaby-Baby-Loungers-Recalled-Due-to-Risk-of-Serious-Injury-or-Death-from-Suffocation-and-Fall-Hazards-Violates-Mandatory-Standard-for-Infant-Sleep-Products) 2026-06-18 RecallID 10830：重合 0%；标题：Joolz Recalls Aer2 Car Seat Adapters for Strollers Due to Risk of Serious Injury or Death from Suffocation and Fall Hazards; Violates Mandatory Standard for Infant Sleep Products

### 没有危害描述

- [25-326](https://www.cpsc.gov/Recalls/2025/NTI-Brand-Boilers-Recalled-Due-to-Fire-and-Carbon-Monoxide-CO-Poisoning-Hazards-and-Risk-of-Serious-Injury-or-Death-Made-by-NTI-Boilers) 2025-06-05 RecallID 10306：
- [26-162](https://www.cpsc.gov/Recalls/2026/SereneLife-Home-Recalls-Above-Ground-Pools-48-Inches-and-Taller-Due-to-Drowning-Hazard) 2025-12-18 RecallID 10537：

### 链接写法不统一（已统一）

- [24-021](https://www.cpsc.gov/Recalls/2024/Amer%20Sports%20Winter%20&%20Outdoor%20Recalls%20Ski%20Touring%20Bindings%20Due%20to%20Fall%20and%20Injury%20Hazards) 2023-11-09 RecallID 9751：space-encoded；原始链接：https://www.cpsc.gov/Recalls/2024/Amer Sports Winter & Outdoor Recalls Ski Touring Bindings Due to Fall and Injury Hazards
- [24-117](https://www.cpsc.gov/Recalls/2024/Electrolux-Group-Recalls-Frigidaire%20Rear-Controlled-Ranges-Due-to-Electrical-Shock-and-Electrocution-Hazards) 2024-02-15 RecallID 9852：space-encoded；原始链接：https://www.cpsc.gov/Recalls/2024/Electrolux-Group-Recalls-Frigidaire Rear-Controlled-Ranges-Due-to-Electrical-Shock-and-Electrocution-Hazards
- [24-147](https://www.cpsc.gov/Recalls/2024/Getallfun-Recalls-High-Powered%20Magnetic%20Ball%20Sets%20Due%20to%20Ingestion-Hazard-Failure-to-Meet-Federal-Safety-Regulation-for-Toy-Magnet-Sets) 2024-03-07 RecallID 9882：space-encoded；原始链接：https://www.cpsc.gov/Recalls/2024/Getallfun-Recalls-High-Powered Magnetic Ball Sets Due to Ingestion-Hazard-Failure-to-Meet-Federal-Safety-Regulation-for-Toy-Magnet-Sets
- [24-159](https://www.cpsc.gov/Recalls/2024/Best-Buy-Recalls-Insignia-Air%20Fryers-and-Air-Fryer-Ovens-Due-to-Fire-Burn-and-Laceration-Hazards) 2024-03-14 RecallID 9892：space-encoded；原始链接：https://www.cpsc.gov/Recalls/2024/Best-Buy-Recalls-Insignia-Air Fryers-and-Air-Fryer-Ovens-Due-to-Fire-Burn-and-Laceration-Hazards
- [24-172](https://www.cpsc.gov/Recalls/2024/BRS-and-BULin-Liquid-Fuel-Bottles-Recalled-Due-to-Risk-of-Burn-and-Poisoning-Violation%20of%20the%20Childrens-Burn-Prevention-Safety-Act-Sold-Exclusively-on-Amazon-com-by-Tentock) 2024-03-21 RecallID 9900：space-encoded；原始链接：https://www.cpsc.gov/Recalls/2024/BRS-and-BULin-Liquid-Fuel-Bottles-Recalled-Due-to-Risk-of-Burn-and-Poisoning-Violation of the Childrens-Burn-Prevention-Safety-Act-Sold-Exclusively
- [24-322](https://www.cpsc.gov/Recalls/2024/Torquay%20eTrading%20Recalls%20Essential%20Values%20Golf%20Grip%20Solvent%20and-Golf-Grip-Kits-Due-to-Risk-of-Poisoning-Violation-of-the-Federal-Hazardous-Substances-Act) 2024-07-25 RecallID 10018：space-encoded；原始链接：https://www.cpsc.gov/Recalls/2024/Torquay eTrading Recalls Essential Values Golf Grip Solvent and-Golf-Grip-Kits-Due-to-Risk-of-Poisoning-Violation-of-the-Federal-Hazardous-Substanc
- [25-064](https://www.cpsc.gov/Recalls/2025/Touch-of-Class-Recalls-Wall-Teester%20-Bed-Crowns-Due-to-Injury-Hazard) 2024-12-12 RecallID 10108：space-encoded；原始链接：https://www.cpsc.gov/Recalls/2025/Touch-of-Class-Recalls-Wall-Teester -Bed-Crowns-Due-to-Injury-Hazard
- [26-724](https://www.cpsc.gov/Recalls/2026/Little-Loves-Co-Recalls-Youth-Clothing-with-Drawstrings-Due-to-Risk-of-Serious-Injury-or-Death-from-Entrapment-Hazard) 2026-08-27 RecallID 10951：no-www；原始链接：https://cpsc.gov/Recalls/2026/Little-Loves-Co-Recalls-Youth-Clothing-with-Drawstrings-Due-to-Risk-of-Serious-Injury-or-Death-from-Entrapment-Hazard
- [26-722](https://www.cpsc.gov/Recalls/2026/Excel-Industries-Recalls-Accessory-LED-Light-Kits-Due-to-Risk-of-Serious-Injury-from-Fire-Hazard) 2026-08-27 RecallID 10952：no-www；原始链接：https://cpsc.gov/Recalls/2026/Excel-Industries-Recalls-Accessory-LED-Light-Kits-Due-to-Risk-of-Serious-Injury-from-Fire-Hazard
- [26-717](https://www.cpsc.gov/Recalls/2026/Conair-Expands-Recall-of-Cuisinart-Grill-Brushes-Due-to-Ingestion-Hazard-Over-3-6-Million-Brushes-Now-Recalled) 2026-08-27 RecallID 10953：no-www；原始链接：https://cpsc.gov/Recalls/2026/Conair-Expands-Recall-of-Cuisinart-Grill-Brushes-Due-to-Ingestion-Hazard-Over-3-6-Million-Brushes-Now-Recalled
- [26-725](https://www.cpsc.gov/Recalls/2026/Pressure-Washers-Recalled-Due-to-Serious-Risk-of-Injury-or-Death-from-Shock-and-Electrocution-Hazards-Sold-on-Amazon-by-YERYORK) 2026-08-27 RecallID 10954：no-www；原始链接：https://cpsc.gov/Recalls/2026/Pressure-Washers-Recalled-Due-to-Serious-Risk-of-Injury-or-Death-from-Shock-and-Electrocution-Hazards-Sold-on-Amazon-by-YERYORK
- [26-720](https://www.cpsc.gov/Recalls/2026/AudioLineOut-Recalls-Studio-Six-Headphone-Amplifiers-Due-to-Risk-of-Serious-Injury-or-Death-from-Electrocution-Hazard) 2026-08-27 RecallID 10955：no-www；原始链接：https://cpsc.gov/Recalls/2026/AudioLineOut-Recalls-Studio-Six-Headphone-Amplifiers-Due-to-Risk-of-Serious-Injury-or-Death-from-Electrocution-Hazard
- [26-723](https://www.cpsc.gov/Recalls/2026/Steelite-Pressure-Washers-Recalled-Due-to-Risk-of-Serious-Injury-or-Death-from-Shock-and-Electrocution-Hazards-Sold-on-Amazon-by-Longer-3D) 2026-08-27 RecallID 10956：no-www；原始链接：https://cpsc.gov/Recalls/2026/Steelite-Pressure-Washers-Recalled-Due-to-Risk-of-Serious-Injury-or-Death-from-Shock-and-Electrocution-Hazards-Sold-on-Amazon-by-Longer-3D
- [26-726](https://www.cpsc.gov/Recalls/2026/Walmart-Reannounces-Recall-of-Mainstays-Nine-Drawer-Fabric-Dressers-Due-to-Risk-of-Serious-Injury-or-Death-from-Tip-Over-and-Entrapment-Hazards-Walmart-Distributed-Recalled-Dressers-Post-Recall-Sold-to-Consumers-Through-Liquidators) 2026-08-27 RecallID 10957：no-www；原始链接：https://cpsc.gov/Recalls/2026/Walmart-Reannounces-Recall-of-Mainstays-Nine-Drawer-Fabric-Dressers-Due-to-Risk-of-Serious-Injury-or-Death-from-Tip-Over-and-Entrapment-Hazards-Walmart-Distri
- [26-718](https://www.cpsc.gov/Recalls/2026/Diamond-Wipes-International-Recalls-MD-Wipe-Outz-Numbing-Tattoo-Wipes-Due-to-Risk-of-Serious-Injury-or-Death-from-Child-Poisoning-Violate-Mandatory-Standard-for-Child-Resistant-Packaging) 2026-08-27 RecallID 10958：no-www、utm-query；原始链接：https://cpsc.gov/Recalls/2026/Diamond-Wipes-International-Recalls-MD-Wipe-Outz-Numbing-Tattoo-Wipes-Due-to-Risk-of-Serious-Injury-or-Death-from-Child-Poisoning-Violate-Mandatory-
- [26-721](https://www.cpsc.gov/Recalls/2026/Kmaier-Recalls-Infant-Walkers-Due-to-Risk-of-Serious-Injury-or-Death-from-Fall-Hazard-Violate-Mandatory-Standard-for-Infant-Walkers) 2026-08-27 RecallID 10959：no-www；原始链接：https://cpsc.gov/Recalls/2026/Kmaier-Recalls-Infant-Walkers-Due-to-Risk-of-Serious-Injury-or-Death-from-Fall-Hazard-Violate-Mandatory-Standard-for-Infant-Walkers
- [26-727](https://www.cpsc.gov/Recalls/2026/Montessori-Baby-Toy-Sets-Recalled-Due-to-Risk-of-Serious-Injury-or-Death-from-Choking-Violate-Mandatory-Standard-for-Toys-Sold-on-Amazon-by-Chillife-Official) 2026-08-27 RecallID 10960：no-www；原始链接：https://cpsc.gov/Recalls/2026/Montessori-Baby-Toy-Sets-Recalled-Due-to-Risk-of-Serious-Injury-or-Death-from-Choking-Violate-Mandatory-Standard-for-Toys-Sold-on-Amazon-by-Chillife-Official
- [26-719](https://www.cpsc.gov/Recalls/2026/HABA-USA-Recalls-Rainbow-Rattle-Grasping-and-Teething-Toys-Due-to-Risk-of-Serious-Injury-or-Death-from-Choking-and-Ingestion-Hazards) 2026-08-27 RecallID 10961：no-www；原始链接：https://cpsc.gov/Recalls/2026/HABA-USA-Recalls-Rainbow-Rattle-Grasping-and-Teething-Toys-Due-to-Risk-of-Serious-Injury-or-Death-from-Choking-and-Ingestion-Hazards
- [26-732](https://www.cpsc.gov/Recalls/2026/SHEIN-Distribution-Corporation-Recalls-Spiral-Toys-Due-to-Risk-of-Serious-Injury-or-Death-from-Choking-Hazard-Violate-Small-Ball-Ban) 2026-09-03 RecallID 10938：no-www；原始链接：https://cpsc.gov/Recalls/2026/SHEIN-Distribution-Corporation-Recalls-Spiral-Toys-Due-to-Risk-of-Serious-Injury-or-Death-from-Choking-Hazard-Violate-Small-Ball-Ban
- [26-740](https://www.cpsc.gov/Recalls/2026/Truststone-Group-Recalls-XO-Poppy-Power-Trip-Magnetic-Wireless-Power-Banks-Due-to-Fire-and-Burn-Hazards-Sold-Exclusively-at-TJX-and-Marshalls-Stores) 2026-09-03 RecallID 10939：no-www；原始链接：https://cpsc.gov/Recalls/2026/Truststone-Group-Recalls-XO-Poppy-Power-Trip-Magnetic-Wireless-Power-Banks-Due-to-Fire-and-Burn-Hazards-Sold-Exclusively-at-TJX-and-Marshalls-Stores
- [26-741](https://www.cpsc.gov/Recalls/2026/Clorox-Puerto-Rico-Recalls-6-Million-Scented-Mistolin-and-Lestoil-Multi-Purpose-Cleaners-Due-to-Risk-of-Exposure-to-Bacteria) 2026-09-03 RecallID 10940：no-www；原始链接：https://cpsc.gov/Recalls/2026/Clorox-Puerto-Rico-Recalls-6-Million-Scented-Mistolin-and-Lestoil-Multi-Purpose-Cleaners-Due-to-Risk-of-Exposure-to-Bacteria
- [26-730](https://www.cpsc.gov/Recalls/2026/Nanjing-Wu-Hai-Smart-Home-Appliance-Store-Recalls-Alanca-6-Drawer-Dressers-Due-to-Risk-of-Serious-Injury-or-Death-from-Tip-Over-and-Entrapment-Hazards-Violate-Mandatory-Standard-for-Clothing-Storage-Units) 2026-09-03 RecallID 10941：no-www；原始链接：https://cpsc.gov/Recalls/2026/Nanjing-Wu-Hai-Smart-Home-Appliance-Store-Recalls-Alanca-6-Drawer-Dressers-Due-to-Risk-of-Serious-Injury-or-Death-from-Tip-Over-and-Entrapment-Hazards-Violate
- [26-736](https://www.cpsc.gov/Recalls/2026/Gizoon-Direct-Recalls-Six-Drawer-Double-Dressers-Due-to-Risk-of-Serious-Injury-or-Death-from-Tip-Over-and-Entrapment-Hazards-Violates-Mandatory-Standard-for-Clothing-Storage-Units) 2026-09-03 RecallID 10942：no-www；原始链接：https://cpsc.gov/Recalls/2026/Gizoon-Direct-Recalls-Six-Drawer-Double-Dressers-Due-to-Risk-of-Serious-Injury-or-Death-from-Tip-Over-and-Entrapment-Hazards-Violates-Mandatory-Standard-for-C
- [26-739](https://www.cpsc.gov/Recalls/2026/Skip-Hop-Recalls-Baby-Sesame-Street-Elmo-Silicone-Teethers-Due-to-Risk-of-Serious-Injury-or-Death-from-Choking-Hazard) 2026-09-03 RecallID 10943：no-www；原始链接：https://cpsc.gov/Recalls/2026/Skip-Hop-Recalls-Baby-Sesame-Street-Elmo-Silicone-Teethers-Due-to-Risk-of-Serious-Injury-or-Death-from-Choking-Hazard
- [26-735](https://www.cpsc.gov/Recalls/2026/Branch-Recalls-Ergonomic-Chairs-Due-to-Fall-Hazard) 2026-09-03 RecallID 10944：no-www；原始链接：https://cpsc.gov/Recalls/2026/Branch-Recalls-Ergonomic-Chairs-Due-to-Fall-Hazard
- [26-738](https://www.cpsc.gov/Recalls/2026/GIHNJSI-Squeezy-Dumplings-Toys-Recalled-Due-to-Serious-Ingestion-Choking-and-Obstruction-Hazards-Sold-on-Amazon-by-Chenyuanhui) 2026-09-03 RecallID 10945：no-www；原始链接：https://cpsc.gov/Recalls/2026/GIHNJSI-Squeezy-Dumplings-Toys-Recalled-Due-to-Serious-Ingestion-Choking-and-Obstruction-Hazards-Sold-on-Amazon-by-Chenyuanhui
- [26-746](https://www.cpsc.gov/Recalls/2026/MONDRAKER-USA-Recalls-Mountain-Bicycles-Equipped-with-ONOFF-S9-Carbon-MTB-Handlebars-Due-to-Risk-of-Serious-Injury-or-Death-from-Fall-Hazard) 2026-09-03 RecallID 10946：no-www；原始链接：https://cpsc.gov/Recalls/2026/MONDRAKER-USA-Recalls-Mountain-Bicycles-Equipped-with-ONOFF-S9-Carbon-MTB-Handlebars-Due-to-Risk-of-Serious-Injury-or-Death-from-Fall-Hazard
- [26-734](https://www.cpsc.gov/Recalls/2026/Daikin-Comfort-Technologies-Manufacturing-Recalls-Amana-Through-The-Wall-Air-Conditioners-and-Heat-Pumps-Due-to-Risk-of-Serious-Injury-from-Fire) 2026-09-03 RecallID 10947：no-www；原始链接：https://cpsc.gov/Recalls/2026/Daikin-Comfort-Technologies-Manufacturing-Recalls-Amana-Through-The-Wall-Air-Conditioners-and-Heat-Pumps-Due-to-Risk-of-Serious-Injury-from-Fire
- [26-731](https://www.cpsc.gov/Recalls/2026/Audio-Partnership-Recalls-Cambridge-Audio-Yoyo-M-Portable-Bluetooth-Speakers-Due-to-Fire-Hazard) 2026-09-03 RecallID 10948：no-www；原始链接：https://cpsc.gov/Recalls/2026/Audio-Partnership-Recalls-Cambridge-Audio-Yoyo-M-Portable-Bluetooth-Speakers-Due-to-Fire-Hazard
- [26-733](https://www.cpsc.gov/Recalls/2026/Adult-Portable-Bed-Rails-Recalled-Due-to-Risk-of-Serious-Injury-or-Death-from-Entrapment-and-Asphyxiation-Violate-Mandatory-Standard-for-Adult-Portable-Bed-Rails-Sold-on-Amazon-by-Loyoda-Direct-and-Loyoda) 2026-09-03 RecallID 10949：no-www；原始链接：https://cpsc.gov/Recalls/2026/Adult-Portable-Bed-Rails-Recalled-Due-to-Risk-of-Serious-Injury-or-Death-from-Entrapment-and-Asphyxiation-Violate-Mandatory-Standard-for-Adult-Portable-Bed-Ra
- [26-737](https://www.cpsc.gov/Recalls/2026/OKK-Trading-Recalls-Rainbow-Mystery-Squishy-Bun-Toys-Due-to-Risk-of-Serious-Injury-or-Death-from-Water-Bead-Ingestion-Violate-Mandatory-Standard-for-Toys) 2026-09-03 RecallID 10950：no-www；原始链接：https://cpsc.gov/Recalls/2026/OKK-Trading-Recalls-Rainbow-Mystery-Squishy-Bun-Toys-Due-to-Risk-of-Serious-Injury-or-Death-from-Water-Bead-Ingestion-Violate-Mandatory-Standard-for-Toys
- [26-748](https://www.cpsc.gov/Recalls/2026/Ricky-Joy-Recalls-More-Than-2-3-Million-Sour-Crush-Candy-Bottles-Due-to-Risk-of-Serious-Injury-or-Death-from-Choking-Hazard) 2026-09-10 RecallID 10962：no-www；原始链接：https://cpsc.gov/Recalls/2026/Ricky-Joy-Recalls-More-Than-2-3-Million-Sour-Crush-Candy-Bottles-Due-to-Risk-of-Serious-Injury-or-Death-from-Choking-Hazard
- [26-755](https://www.cpsc.gov/Recalls/2026/Prepared-Hero-Recalls-Fire-Spray-Canisters-Due-to-Risk-of-Serious-Injury-or-Death-from-Fire-and-Burn-Hazards) 2026-09-10 RecallID 10963：no-www；原始链接：https://cpsc.gov/Recalls/2026/Prepared-Hero-Recalls-Fire-Spray-Canisters-Due-to-Risk-of-Serious-Injury-or-Death-from-Fire-and-Burn-Hazards
- [26-761](https://www.cpsc.gov/Recalls/2026/Cade-California-Electronic-Recalls-Finger-Light-Toys-Due-to-Risk-of-Serious-Injury-or-Death-from-Battery-Ingestion-Violate-Mandatory-Standard-for-Toys) 2026-09-10 RecallID 10964：no-www；原始链接：https://cpsc.gov/Recalls/2026/Cade-California-Electronic-Recalls-Finger-Light-Toys-Due-to-Risk-of-Serious-Injury-or-Death-from-Battery-Ingestion-Violate-Mandatory-Standard-for-Toys
- [26-753](https://www.cpsc.gov/Recalls/2026/SQT-Recalls-Lontcs-Busy-Boards-Due-to-Risk-of-Serious-Injury-from-Lead-Poisoning-Violate-Federal-Lead-Paint-Ban) 2026-09-10 RecallID 10965：no-www；原始链接：https://cpsc.gov/Recalls/2026/SQT-Recalls-Lontcs-Busy-Boards-Due-to-Risk-of-Serious-Injury-from-Lead-Poisoning-Violate-Federal-Lead-Paint-Ban
- [26-763](https://www.cpsc.gov/Recalls/2026/Triumph-Motorcycles-Recalls-Closed-Course-Competition-Motorcycles-Due-to-Risk-of-Serious-Injury-or-Death-from-Crash-Hazard) 2026-09-10 RecallID 10966：no-www；原始链接：https://cpsc.gov/Recalls/2026/Triumph-Motorcycles-Recalls-Closed-Course-Competition-Motorcycles-Due-to-Risk-of-Serious-Injury-or-Death-from-Crash-Hazard
- [26-754](https://www.cpsc.gov/Recalls/2026/Guang-Zhou-Recalls-Wantefully-Hair-Dryer-Brushes-Due-to-Risk-of-Serious-Injury-or-Death-from-Electrocution-Shock-and-Burn-Hazards-Violate-Federal-Regulations) 2026-09-10 RecallID 10967：no-www；原始链接：https://cpsc.gov/Recalls/2026/Guang-Zhou-Recalls-Wantefully-Hair-Dryer-Brushes-Due-to-Risk-of-Serious-Injury-or-Death-from-Electrocution-Shock-and-Burn-Hazards-Violate-Federal-Regulations
- [26-756](https://www.cpsc.gov/Recalls/2026/Dual-Fuel-Ranges-Recalled-Due-to-Risk-of-Serious-Injury-or-Death-from-Fire-or-Explosion-Hazards-Manufactured-by-AGA-Rangemaster) 2026-09-10 RecallID 10968：no-www；原始链接：https://cpsc.gov/Recalls/2026/Dual-Fuel-Ranges-Recalled-Due-to-Risk-of-Serious-Injury-or-Death-from-Fire-or-Explosion-Hazards-Manufactured-by-AGA-Rangemaster
- [26-749](https://www.cpsc.gov/Recalls/2026/Victgoal-Recalls-Bicycle-Helmets-Due-to-Risk-of-Serious-Injury-or-Death-from-Head-Injury-Violate-Mandatory-Standard-for-Bicycle-Helmets) 2026-09-10 RecallID 10969：no-www；原始链接：https://cpsc.gov/Recalls/2026/Victgoal-Recalls-Bicycle-Helmets-Due-to-Risk-of-Serious-Injury-or-Death-from-Head-Injury-Violate-Mandatory-Standard-for-Bicycle-Helmets
- [26-766](https://www.cpsc.gov/Recalls/2026/ZMC-Group-Expands-Recall-of-Light-Up-Childrens-Toys-Due-to-Risk-of-Serious-Injury-or-Death-from-Battery-Ingestion-Violate-Mandatory-Standard-for-Toys) 2026-09-10 RecallID 10970：no-www；原始链接：https://cpsc.gov/Recalls/2026/ZMC-Group-Expands-Recall-of-Light-Up-Childrens-Toys-Due-to-Risk-of-Serious-Injury-or-Death-from-Battery-Ingestion-Violate-Mandatory-Standard-for-Toys
- ……其余 95 条见 `reports/distribution-1a.json` 的 `data_issues`

### 链接开头写错（已修正）

- [23-137](https://www.cpsc.gov/Recalls/2023/TJX-Recalls-Office-Chairs-Due-to-Fall-Hazard) 2023-03-02 RecallID 9546：原始链接：hhttps://www.cpsc.gov/Recalls/2023/TJX-Recalls-Office-Chairs-Due-to-Fall-Hazard
- [26-479](https://www.cpsc.gov/Recalls/2026/Minka-Lighting-Group-Recalls-Bardon-Series-Pendant-Light-Fixtures-Due-to-Risk-of-Serious-Injury-or-Death-from-an-Impact-Hazard) 2026-05-14 RecallID 10766：原始链接：https:/www.cpsc.gov/Recalls/2026/Minka-Lighting-Group-Recalls-Bardon-Series-Pendant-Light-Fixtures-Due-to-Risk-of-Serious-Injury-or-Death-from-an-Impact-Hazard

### 链接指向另一条召回（按标题和链接的主体词判断）

- [22-164](https://www.cpsc.gov/Recalls/2022/Aurohealth-Recalls-Walgreens-Brand-Acetaminophen-Due-to-Failure-to-Meet-Child-Resistant-Packaging-Requirement-Risk-of-Poisoning) 2022-06-16 RecallID 9330：标题：Aurohealth Recalls Kroger Brand Acetaminophen Due to Failure to Meet Child Resistant Packaging Requirement; Risk of Poisoning；链接的主体词和同链接的另一条召回更吻合

### 链接重复

- [22-161](https://www.cpsc.gov/Recalls/2022/Aurohealth-Recalls-Walgreens-Brand-Acetaminophen-Due-to-Failure-to-Meet-Child-Resistant-Packaging-Requirement-Risk-of-Poisoning) 2022-06-16 RecallID 9327：同一链接出现 2 次
- [22-164](https://www.cpsc.gov/Recalls/2022/Aurohealth-Recalls-Walgreens-Brand-Acetaminophen-Due-to-Failure-to-Meet-Child-Resistant-Packaging-Requirement-Risk-of-Poisoning) 2022-06-16 RecallID 9330：同一链接出现 2 次
