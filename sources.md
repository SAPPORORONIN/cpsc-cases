# 来源登记

格式沿用 us-childrens-sleepwear-compliance 的来源登记表（ID / 等级 / 标题 / 链接 / 访问日期 / 条款号 / 原句摘录 / 备注）。

- **等级**：A-指引 = CPSC 等官方机构发布的原文；B = 官方机构的数据登记页；评审 = 外部评审意见，不是决定。
- 每条召回本身的出处是它自己的 cpsc.gov 召回公告链接（标准化记录的 `url` 字段），不再逐条登记。
- 法规、测试方法的来源从 1b 起登记（SR-05 起），每条都要链接到 eCFR、govinfo 等官方原文。

| ID | 等级 | 标题 | 链接 | 访问日期 | 条款号 | 原句摘录 | 备注 |
|---|---|---|---|---|---|---|---|
| SR-01 | A-指引 | CPSC Recalls Retrieval Web Services Programmers Guide, Version 1.4, September 17, 2018 | https://www.cpsc.gov/s3fs-public/RecallRetrievalWebServicesProgrammersGuide20180917.pdf | 2026-12-25 | “Available Recall Retrieval Search Parameters”一节 | “The Recall retrieval web services perform a case insensitive search for any or all of the following fields using a wildcard search. Data is returned as XML, or optionally as JSON”；“the serch parameters must be spelled exactly as in the above list”；“the API will retrieve ALL exiting recall records, a count exceedinf 8,000, as of September, 2018.”（原文错字照录） | 2026-12-25 直接从 cpsc.gov 下载，文件 SHA-256 `e49a459575f9172b6978325fe239c069613bcd4475ce29295409f567f6252530`。指南未定义 `LastPublishDate` 的含义，也未写更新频率 |
| SR-02 | A-指引 | CPSC Recalls Application Program Interface (API) Information | https://www.cpsc.gov/Recalls/CPSC-Recalls-Application-Program-Interface-API-Information | 2026-12-25 | 正文 | “The information is publicly available to consumers and businesses as well as software and application developers.”；“The API provides machine readable access to publicly available recall information visible on cpsc.gov.” | 页面没有写更新频率、使用条款或调用限制。页面示例用 `Title=Child`，指南参数表写 `RecallTitle`；本仓库只用 `RecallDateStart`、`RecallDateEnd`、`LastPublishDateStart`、`format` 四个参数，都按指南写法 |
| SR-03 | B | data.gov：Recalls API 数据集登记 | https://catalog-beta.data.gov/dataset/recalls-api | 2026-12-25 | 数据集元数据 | 发布方 U.S. Consumer Product Safety Commission；许可 `http://www.usa.gov/publicdomain/label/1.0/` | 方案阶段用网页抓取工具读取；时间覆盖和更新频率未填 |
| SR-04 | A-指引 | CPSC 召回接口（数据本身） | https://www.saferproducts.gov/RestWebServices/Recall | 每次取数的时间见 `data/raw/fetch-log.jsonl` | — | — | 逐年分段查询 `?format=json&RecallDateStart=YYYY-01-01&RecallDateEnd=YYYY-12-31`；2026-12-25 首次全量取数共 10144 条，逐年分段之和与不带日期条件的整表查询条数相同 |
| R-01 | 评审 | MUSE 对方案的修订意见（JAX 2026-12-25 02:01Z 转来） | — | 2026-12-25 | — | JAX 的话：“你可以听取，可以反驳，以项目完整度 可验证性 为唯一目标。” | 评审意见，不是决定；采纳情况见 `docs/decisions.md` |
