# WiFi6千兆无线路由器评价分析系统

## 项目简介

本系统是华南理工大学软件工程课程设计课题七的实现方案。系统通过网络爬虫自动采集主流电商网站上支持WiFi6及以上协议的千兆无线路由器的产品信息、规格参数和用户评价，利用文本处理技术对评价进行分析，识别产品的优劣势和关注重点，为消费者提供选型参考。

## 功能特性

- **数据采集**：自动抓取路由器产品信息、价格、规格参数和用户评论
- **数据清洗**：去除异常数据、文本预处理
- **文本分析**：中文分词、关键词提取、情感分析（待实现）
- **可视化展示**：生成对比图表、词云等（待实现）

## 技术栈

- Python 3.x
- requests / BeautifulSoup4（网页抓取）
- jieba（中文分词）
- pandas（数据处理）
- matplotlib / pyecharts（可视化）

## 项目结构

```
router_analysis/
├── main.py                  # 主入口
├── config.json              # 配置文件
├── requirements.txt         # 依赖包列表
├── README.md                # 项目说明文档
├── data/                    # 数据存储目录
│   ├── all_data.json        # 完整数据（产品+规格+评论）
│   ├── products.csv         # 产品列表
│   └── reviews.csv          # 评论数据
└── src/                     # 源代码目录
    ├── __init__.py
    ├── zol_scraper.py       # ZOL爬虫（产品+规格+评论+价格）
    ├── scraper.py           # 电商爬虫（苏宁等）
    ├── data_storage.py      # 数据存储模块
    └── mock_data.py         # 模拟数据生成器
```

## 环境配置

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

主要依赖：
- requests >= 2.31.0
- beautifulsoup4 >= 4.12.0
- lxml >= 4.9.0
- fake-useragent >= 1.4.0
- jieba >= 0.42.1
- pandas >= 2.1.0
- matplotlib >= 3.8.0

### 2. 网络要求

需要连接互联网以访问数据源网站。

## 使用方法

### 数据采集

```bash
# 采集22款WiFi6产品，每款100条评论（推荐）
python main.py --products 22 --review-pages 10

# 采集5款产品，每款50条评论（快速测试）
python main.py --products 5 --review-pages 5

# 采集所有路由器产品（包括非WiFi6）
python main.py --products 50 --all

# 使用模拟数据测试
python main.py --mock
```

### 参数说明

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--products` | 最大产品数量 | 50 |
| `--review-pages` | 每个产品评论页数（每页约12条） | 2 |
| `--output` | 输出目录 | data |
| `--mock` | 使用模拟数据 | False |
| `--all` | 包含所有路由器（不过滤WiFi6） | False |

## 数据来源

| 数据类型 | 来源 | 说明 |
|----------|------|------|
| 产品列表 | 中关村在线（ZOL） | WiFi6/WiFi7路由器产品 |
| 价格信息 | 中关村在线（ZOL） | 参考价格 |
| 规格参数 | 中关村在线（ZOL） | 传输速率、频段、接口等 |
| 用户评论 | 中关村在线（ZOL） | 用户真实评价 |

## 数据规模

当前采集数据：

- **产品数量**：22款WiFi6/WiFi7路由器
- **评论数量**：1640条（含产品评分）
- **评分范围**：8.3 ~ 10.0（10分制）
- **价格区间**：99元 ~ 13996元
- **品牌覆盖**：小米、华为、TP-LINK、腾达、中兴、荣耀、华硕、Redmi

## 数据格式

### 产品数据（products.csv / all_data.json）

```json
{
  "platform": "ZOL",
  "product_id": "1382322",
  "name": "小米 路由器AX3000",
  "price": "349",
  "link": "https://detail.zol.com.cn/wireless_router/index1382322.shtml",
  "specs": {
    "产品类型": "家用无线路由器",
    "网络标准": "IEEE 802.11a/b/g/n/ac/ax",
    "最高传输速率": "2976Mbps",
    "频率范围": "双频（2.4GHz，5GHz）",
    "网络接口": "1个10/100/1000Mbps WAN口，3个10/100/1000Mbps LAN口",
    "天线数量": "4根",
    "MU-MIMO": "支持，2x2",
    "MESH组网": "支持，多机型混合Mesh组网"
  }
}
```

### 评论数据（reviews.csv）

```json
{
  "platform": "ZOL",
  "product_id": "1382322",
  "user": "一蓑烟雨两袖清风",
  "content": "非常不错的一款路由器，信号上面稍微好一点...",
  "score": 8.9,
  "time": "2022-05-09",
  "useful": 0
}
```

评分说明：score为产品总体评分（10分制），从ZOL桌面版评论页提取

## 后续开发计划

- [ ] 文本分析模块：jieba分词、TF-IDF关键词提取、情感分析
- [ ] 可视化模块：价格对比图、评分分布图、优缺点词云
- [ ] 数据导出：生成分析报告

## 注意事项

1. 请合理设置请求间隔，避免对目标网站造成过大压力
2. 数据仅供学术研究使用，请勿用于商业用途
3. 网站结构可能变化，如遇到抓取失败请检查选择器是否需要更新

## 作者信息

- 课题方向：千兆无线路由器评价分析
- 联系导师：黄平 13302332400

## 许可证

本项目仅用于华南理工大学软件工程课程设计，不用于商业用途。
