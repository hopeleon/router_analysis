"""
WiFi6路由器评价分析系统 - 主入口
数据来源：中关村在线（ZOL）- 产品数据 + 评论数据 + 价格
"""

import argparse
import json
import logging
import time
import random
from typing import List, Dict

from src.zol_scraper import ZOLScraper
from src.data_storage import DataStorage
from src.mock_data import generate_mock_data

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class RouterAnalysis:
    """路由器评价分析主类"""

    def __init__(self, output_dir: str = "data"):
        self.storage = DataStorage(output_dir)
        self.zol_scraper = ZOLScraper()

    def run(self, max_products: int = 10, max_review_pages: int = 2, include_all: bool = False):
        """
        运行数据采集
        数据来源：中关村在线（ZOL）- 产品数据 + 规格 + 评论 + 价格

        Args:
            max_products: 最大产品数量
            max_review_pages: 每个产品最大评论页数
            include_all: 是否包含所有路由器（不过滤WiFi6）
        """
        logger.info("=" * 50)
        logger.info("WiFi6路由器评价分析系统 - 数据采集")
        logger.info("=" * 50)

        # 第一步：从ZOL获取路由器产品列表（带价格）
        logger.info("\n[1/4] 从ZOL获取路由器产品列表...")
        zol_products = self.zol_scraper.search_products(max_products=max_products, include_all=include_all)

        # 第二步：获取每个产品的规格参数和总体评分
        logger.info("\n[2/4] 获取产品规格参数和评分...")
        for i, product in enumerate(zol_products, 1):
            product_id = product['product_id']
            logger.info(f"[{i}/{len(zol_products)}] {product['name'][:30]}...")

            specs = self.zol_scraper.get_product_specs(product_id)
            product['specs'] = specs

            # 获取产品总体评分（10分制）
            product_score = self.zol_scraper.get_product_score(product_id)
            product['product_score'] = product_score

            time.sleep(random.uniform(0.5, 1))

        # 第三步：获取每个产品的评论（移动版，支持翻页）
        logger.info("\n[3/4] 获取产品评论...")
        all_reviews = []

        for i, product in enumerate(zol_products, 1):
            product_id = product['product_id']
            product_score = product.get('product_score', 0)
            logger.info(f"[{i}/{len(zol_products)}] {product['name'][:30]}... (评分: {product_score})")

            reviews = self.zol_scraper.get_product_reviews(
                product_id,
                max_pages=max_review_pages
            )

            # 将产品总体评分赋给每条评论
            for review in reviews:
                review['score'] = product_score

            all_reviews.extend(reviews)

            time.sleep(random.uniform(1, 2))

        # 数据已经包含价格和规格
        products = zol_products

        # 保存数据
        logger.info("\n[4/4] 保存数据...")
        self.storage.save_products_csv(products, 'products.csv')
        self.storage.save_reviews_csv(all_reviews, 'reviews.csv')
        self.storage.save_json({'products': products, 'reviews': all_reviews}, 'all_data.json')

        logger.info("\n" + "=" * 50)
        logger.info(f"数据采集完成!")
        logger.info(f"产品数量: {len(products)}")
        logger.info(f"评论数量: {len(all_reviews)}")
        logger.info("=" * 50)

        return products, all_reviews


def main():
    parser = argparse.ArgumentParser(description='WiFi6路由器评价分析系统')
    parser.add_argument('--products', type=int, default=50, help='最大产品数量')
    parser.add_argument('--review-pages', type=int, default=2, help='每个产品评论页数')
    parser.add_argument('--output', default='data', help='输出目录')
    parser.add_argument('--mock', action='store_true', help='使用模拟数据')
    parser.add_argument('--all', action='store_true', help='包含所有路由器（不过滤WiFi6）')

    args = parser.parse_args()

    if args.mock:
        logger.info("使用模拟数据模式")
        data = generate_mock_data(reviews_per_product=50)

        storage = DataStorage(args.output)
        storage.save_json(data, 'mock_data.json')
        storage.save_products_csv(data['products'], 'mock_products.csv')
        storage.save_reviews_csv(data['reviews'], 'mock_reviews.csv')

        logger.info(f"模拟数据已生成: {len(data['products'])} 个产品, {len(data['reviews'])} 条评论")
    else:
        analyzer = RouterAnalysis(output_dir=args.output)
        analyzer.run(
            max_products=args.products,
            max_review_pages=args.review_pages,
            include_all=args.all,
        )


if __name__ == '__main__':
    main()
