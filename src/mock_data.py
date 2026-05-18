"""
模拟数据生成器
用于开发测试，生成模拟的路由器产品和评论数据
"""

import random
import json
from typing import List, Dict
from datetime import datetime, timedelta


# 模拟产品数据
MOCK_PRODUCTS = [
    {
        'platform': '苏宁',
        'product_id': '10001',
        'name': 'TP-LINK AX3000 WiFi6千兆无线路由器 5G双频 全千兆端口',
        'price': '249',
        'comments': '50万+',
        'shop': 'TP-LINK官方旗舰店',
        'link': 'https://product.suning.com/0000000000/10001.html',
        'specs': {
            '品牌': 'TP-LINK',
            '型号': 'AX3000',
            '协议': 'WiFi6',
            '频段': '2.4GHz/5GHz',
            '速率': '3000Mbps',
            '端口': '千兆',
        }
    },
    {
        'platform': '苏宁',
        'product_id': '10002',
        'name': '小米路由器AX3000 WiFi6 3000M无线速率 2.5G网口',
        'price': '299',
        'comments': '30万+',
        'shop': '小米官方旗舰店',
        'link': 'https://product.suning.com/0000000000/10002.html',
        'specs': {
            '品牌': '小米',
            '型号': 'AX3000',
            '协议': 'WiFi6',
            '频段': '2.4GHz/5GHz',
            '速率': '3000Mbps',
            '端口': '2.5G千兆',
        }
    },
    {
        'platform': '苏宁',
        'product_id': '10003',
        'name': '华为WiFi AX3 Pro WiFi6+ 3000Mbps 千兆路由器',
        'price': '349',
        'comments': '40万+',
        'shop': '华为官方旗舰店',
        'link': 'https://product.suning.com/0000000000/10003.html',
        'specs': {
            '品牌': '华为',
            '型号': 'AX3 Pro',
            '协议': 'WiFi6+',
            '频段': '2.4GHz/5GHz',
            '速率': '3000Mbps',
            '端口': '千兆',
        }
    },
    {
        'platform': '苏宁',
        'product_id': '10004',
        'name': '腾达AX12 WiFi6千兆路由器 信号强穿墙王 5G双频',
        'price': '159',
        'comments': '20万+',
        'shop': '腾达官方旗舰店',
        'link': 'https://product.suning.com/0000000000/10004.html',
        'specs': {
            '品牌': '腾达',
            '型号': 'AX12',
            '协议': 'WiFi6',
            '频段': '2.4GHz/5GHz',
            '速率': '1800Mbps',
            '端口': '千兆',
        }
    },
    {
        'platform': '苏宁',
        'product_id': '10005',
        'name': '华硕RT-AX86U WiFi6电竞路由器 5700M双频2.5G端口',
        'price': '1299',
        'comments': '10万+',
        'shop': '华硕官方旗舰店',
        'link': 'https://product.suning.com/0000000000/10005.html',
        'specs': {
            '品牌': '华硕',
            '型号': 'RT-AX86U',
            '协议': 'WiFi6',
            '频段': '2.4GHz/5GHz',
            '速率': '5700Mbps',
            '端口': '2.5G千兆',
        }
    },
    {
        'platform': '苏宁',
        'product_id': '10006',
        'name': '中兴AX5400Pro WiFi6千兆路由器 自研芯片 5G双频',
        'price': '399',
        'comments': '15万+',
        'shop': '中兴官方旗舰店',
        'link': 'https://product.suning.com/0000000000/10006.html',
        'specs': {
            '品牌': '中兴',
            '型号': 'AX5400Pro',
            '协议': 'WiFi6',
            '频段': '2.4GHz/5GHz',
            '速率': '5400Mbps',
            '端口': '千兆',
        }
    },
    {
        'platform': '苏宁',
        'product_id': '10007',
        'name': '锐捷星耀X32 PRO WiFi6路由器 3200M千兆穿墙',
        'price': '269',
        'comments': '8万+',
        'shop': '锐捷官方旗舰店',
        'link': 'https://product.suning.com/0000000000/10007.html',
        'specs': {
            '品牌': '锐捷',
            '型号': 'X32 PRO',
            '协议': 'WiFi6',
            '频段': '2.4GHz/5GHz',
            '速率': '3200Mbps',
            '端口': '千兆',
        }
    },
    {
        'platform': '苏宁',
        'product_id': '10008',
        'name': '网件RAX50 WiFi6路由器 AX5400M 5G双频千兆',
        'price': '599',
        'comments': '5万+',
        'shop': '网件官方旗舰店',
        'link': 'https://product.suning.com/0000000000/10008.html',
        'specs': {
            '品牌': '网件',
            '型号': 'RAX50',
            '协议': 'WiFi6',
            '频段': '2.4GHz/5GHz',
            '速率': '5400Mbps',
            '端口': '千兆',
        }
    },
]

# 模拟评论模板
REVIEW_TEMPLATES = {
    '好评': [
        '信号很强，穿墙效果好，覆盖全屋没问题',
        '网速很快，看视频不卡顿，游戏延迟低',
        '设置简单，APP操作方便，很快就能用',
        '外观好看，做工精致，散热效果好',
        '性价比很高，这个价格买到这个品质很满意',
        '传输稳定，多设备连接不掉线',
        'WiFi6速度快，比之前的路由器快多了',
        '品牌值得信赖，质量有保障',
    ],
    '中评': [
        '信号一般，隔墙后有点弱',
        '偶尔会掉线，需要重启',
        '价格有点贵，但功能还行',
        '设置有点复杂，不太容易上手',
        '散热一般，长时间使用有点热',
    ],
    '差评': [
        '信号很差，穿墙效果不好',
        '经常掉线，不稳定',
        '网速慢，达不到标称速度',
        '做工粗糙，塑料感强',
        '客服态度差，售后不好',
    ]
}

# 用户名列表
USER_NAMES = [
    '用户A', '用户B', '用户C', '用户D', '用户E',
    '数码爱好者', '网络达人', '科技控', '游戏玩家', '办公用户',
    '家庭用户', '学生党', '租房族', '别墅用户', '小户型',
]


def generate_mock_reviews(product_id: str, count: int = 50) -> List[Dict]:
    """
    生成模拟评论数据

    Args:
        product_id: 产品ID
        count: 评论数量

    Returns:
        评论列表
    """
    reviews = []

    # 评论类型分布：70%好评，20%中评，10%差评
    review_types = ['好评'] * 70 + ['中评'] * 20 + ['差评'] * 10

    for i in range(count):
        review_type = random.choice(review_types)
        content = random.choice(REVIEW_TEMPLATES[review_type])

        # 根据评论类型设置评分
        if review_type == '好评':
            score = random.choice([4, 5])
        elif review_type == '中评':
            score = 3
        else:
            score = random.choice([1, 2])

        # 生成随机时间（最近一年内）
        days_ago = random.randint(0, 365)
        review_time = datetime.now() - timedelta(days=days_ago)

        reviews.append({
            'platform': '苏宁',
            'product_id': product_id,
            'user': random.choice(USER_NAMES),
            'content': content,
            'score': score,
            'time': review_time.strftime('%Y-%m-%d %H:%M:%S'),
            'useful': random.randint(0, 100),
        })

    return reviews


def generate_mock_data(num_products: int = 8, reviews_per_product: int = 50) -> Dict:
    """
    生成完整的模拟数据

    Args:
        num_products: 产品数量
        reviews_per_product: 每个产品的评论数量

    Returns:
        包含产品和评论的字典
    """
    products = MOCK_PRODUCTS[:num_products]

    all_reviews = []
    for product in products:
        reviews = generate_mock_reviews(product['product_id'], reviews_per_product)
        all_reviews.extend(reviews)

    return {
        'products': products,
        'reviews': all_reviews,
        'generate_time': datetime.now().isoformat(),
    }


if __name__ == '__main__':
    # 测试数据生成
    data = generate_mock_data(3, 10)

    print(f"生成 {len(data['products'])} 个产品")
    print(f"生成 {len(data['reviews'])} 条评论")
    print("\n第一个产品:")
    print(json.dumps(data['products'][0], ensure_ascii=False, indent=2))
    print("\n第一条评论:")
    print(json.dumps(data['reviews'][0], ensure_ascii=False, indent=2))
