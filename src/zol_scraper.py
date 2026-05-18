"""
ZOL（中关村在线）评论爬虫
用于抓取路由器用户评论
"""

import re
import json
import logging
import requests
from typing import List, Dict, Optional
from bs4 import BeautifulSoup
from fake_useragent import UserAgent

logger = logging.getLogger(__name__)


class ZOLScraper:
    """ZOL评论爬虫"""

    BASE_URL = "https://detail.zol.com.cn/wireless_router/"
    MOBILE_BASE = "https://wap.zol.com.cn"

    def __init__(self):
        self.session = requests.Session()
        self.ua = UserAgent()

    def _get_headers(self) -> Dict:
        return {
            'User-Agent': self.ua.random,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        }

    def search_products(self, keyword: str = "WiFi6路由器", max_products: int = 10, include_all: bool = False) -> List[Dict]:
        """
        搜索ZOL路由器产品

        Args:
            keyword: 搜索关键词
            max_products: 最大产品数量
            include_all: 是否包含所有路由器（不过滤WiFi6）

        Returns:
            产品列表
        """
        products = []

        try:
            url = self.BASE_URL
            headers = self._get_headers()
            response = self.session.get(url, headers=headers, timeout=15)

            # ZOL使用GBK编码
            content = response.content.decode('gbk', errors='ignore')
            soup = BeautifulSoup(content, 'lxml')

            # 查找产品链接
            product_links = soup.select('a[href*="/wireless_router/index"]')

            seen_ids = set()
            for link in product_links:
                href = link.get('href', '')
                name = link.get_text(strip=True)

                # 提取产品ID
                id_match = re.search(r'/index(\d+)\.shtml', href)
                if not id_match:
                    continue

                product_id = id_match.group(1)
                if product_id in seen_ids or not name or len(name) < 5:
                    continue

                seen_ids.add(product_id)

                # 过滤WiFi6相关产品（或包含所有）
                if include_all or any(kw in name.lower() for kw in ['wifi6', 'ax', 'be', '6e', '6ghz', '千兆', 'wifi7']):
                    # 获取产品价格
                    price = self._get_product_price(product_id)

                    products.append({
                        'platform': 'ZOL',
                        'product_id': product_id,
                        'name': name,
                        'price': price,
                        'link': f'https://detail.zol.com.cn/wireless_router/index{product_id}.shtml',
                    })

                if len(products) >= max_products:
                    break

        except Exception as e:
            logger.error(f"搜索ZOL产品失败: {e}")

        logger.info(f"ZOL搜索到 {len(products)} 个路由器产品")
        return products

    def _get_product_price(self, product_id: str) -> str:
        """获取ZOL产品价格"""
        try:
            url = f'https://detail.zol.com.cn/wireless_router/index{product_id}.shtml'
            headers = self._get_headers()
            response = self.session.get(url, headers=headers, timeout=10)
            content = response.content.decode('gbk', errors='ignore')
            soup = BeautifulSoup(content, 'lxml')

            # 查找价格元素
            price_elem = soup.select_one('.price-type')
            if price_elem:
                price_text = price_elem.get_text(strip=True)
                # 提取数字
                price_match = re.search(r'(\d+)', price_text)
                if price_match:
                    return price_match.group(1)

            return ''
        except Exception as e:
            logger.warning(f"获取价格失败: {product_id}, {e}")
            return ''

    def get_product_specs(self, product_id: str) -> Dict:
        """
        获取ZOL产品规格参数

        Args:
            product_id: ZOL产品ID

        Returns:
            规格参数字典
        """
        specs = {}
        try:
            url = f'https://detail.zol.com.cn/wireless_router/index{product_id}.shtml'
            headers = self._get_headers()
            response = self.session.get(url, headers=headers, timeout=10)
            content = response.content.decode('gbk', errors='ignore')
            soup = BeautifulSoup(content, 'lxml')

            # 查找规格表格
            tables = soup.select('table')
            for table in tables:
                rows = table.select('tr')
                for row in rows:
                    cells = row.select('td, th')
                    if len(cells) >= 2:
                        key = cells[0].get_text(strip=True)
                        value = cells[1].get_text(strip=True)
                        if key and value and len(key) < 20:
                            specs[key] = value

        except Exception as e:
            logger.warning(f"获取规格失败: {product_id}, {e}")

        return specs

    def get_product_score(self, product_id: str) -> float:
        """
        获取ZOL产品总体评分（桌面版）

        Args:
            product_id: ZOL产品ID

        Returns:
            产品评分（10分制），未获取到返回0
        """
        try:
            url = f'https://detail.zol.com.cn/1420/{product_id}/review.shtml'
            headers = self._get_headers()
            response = self.session.get(url, headers=headers, timeout=10)
            content = response.content.decode('gbk', errors='ignore')
            soup = BeautifulSoup(content, 'lxml')

            # 方式1：从 .total-score strong 直接获取分数
            score_elem = soup.select_one('.total-score strong')
            if score_elem:
                score_text = score_elem.get_text(strip=True)
                score_match = re.search(r'([\d.]+)', score_text)
                if score_match:
                    return float(score_match.group(1))

            # 方式2：从 .no-comments-words strong 直接获取分数
            score_elem = soup.select_one('.no-comments-words strong')
            if score_elem:
                score_text = score_elem.get_text(strip=True)
                score_match = re.search(r'([\d.]+)', score_text)
                if score_match:
                    return float(score_match.group(1))

            # 方式3：从 .total-score-star em 的 width 提取
            star_em = soup.select_one('.total-score-star em')
            if star_em:
                style = star_em.get('style', '')
                width_match = re.search(r'width:\s*(\d+)%', style)
                if width_match:
                    return int(width_match.group(1)) / 10  # 89% -> 8.9

            # 方式4：从 .no-comments-score-star em 的 width 提取
            star_em = soup.select_one('.no-comments-score-star em')
            if star_em:
                style = star_em.get('style', '')
                width_match = re.search(r'width:\s*(\d+)%', style)
                if width_match:
                    return int(width_match.group(1)) / 10  # 89% -> 8.9

        except Exception as e:
            logger.warning(f"获取产品评分失败: {product_id}, {e}")

        return 0

    def get_product_reviews(self, product_id: str, max_pages: int = 20) -> List[Dict]:
        """
        获取ZOL产品评论（移动版，支持翻页获取更多评论）

        Args:
            product_id: ZOL产品ID
            max_pages: 最大页数（每页约12条评论）

        Returns:
            评论列表
        """
        reviews = []

        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/116.0.0.0 Mobile Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            }

            for page in range(1, max_pages + 1):
                # 移动版分页URL格式
                if page == 1:
                    url = f"{self.MOBILE_BASE}/1420/{product_id}/review.html"
                else:
                    url = f"{self.MOBILE_BASE}/1420/{product_id}/review_0_0_0_{page}.html"

                response = self.session.get(url, headers=headers, timeout=15)

                # ZOL使用GBK编码
                content = response.content.decode('gbk', errors='ignore')
                soup = BeautifulSoup(content, 'lxml')

                # 解析评论
                items = soup.select('.list-item')
                if not items:
                    break

                for item in items:
                    review = self._parse_review_item(item, product_id)
                    if review:
                        reviews.append(review)

        except Exception as e:
            logger.error(f"获取ZOL评论失败: {product_id}, {e}")

        logger.info(f"产品 {product_id} 获取 {len(reviews)} 条评论")
        return reviews

    def _parse_review_item(self, item, product_id: str) -> Optional[Dict]:
        """解析移动版单条评论"""
        try:
            text = item.get_text(strip=True)

            # 过滤太短的文本或非评论内容
            if len(text) < 15 or '问大家' in text:
                return None

            # 提取用户名和日期
            # 格式通常是: 用户名 + 日期 + 评论内容
            date_match = re.search(r'(\d{4}-\d{2}-\d{2})', text)
            if date_match:
                date_str = date_match.group(1)
                parts = text.split(date_str, 1)
                user = parts[0].strip() if parts[0] else '匿名用户'
                content = parts[1].strip() if len(parts) > 1 else text

                # 清理内容（去掉"有用(N)回复"等）
                content = re.sub(r'有用\(\d+\)回复$', '', content).strip()
                content = re.sub(r'回复$', '', content).strip()
            else:
                user = '匿名用户'
                content = text
                date_str = ''

            if not content or len(content) < 5:
                return None

            return {
                'platform': 'ZOL',
                'product_id': product_id,
                'user': user,
                'content': content,
                'score': 0,  # 评分由产品总体评分填充
                'time': date_str,
                'useful': 0,
            }
        except Exception as e:
            logger.warning(f"解析评论失败: {e}")
            return None


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)

    scraper = ZOLScraper()

    # 搜索产品
    products = scraper.search_products(max_products=5)
    print(f"\n找到 {len(products)} 个产品")
    for p in products:
        print(f"  - {p['name']}")

    # 获取评论
    if products:
        pid = products[0]['product_id']
        reviews = scraper.get_product_reviews(pid, max_pages=1)
        print(f"\n产品 {products[0]['name']} 的评论:")
        for r in reviews[:3]:
            print(f"  - {r['content'][:60]}...")
