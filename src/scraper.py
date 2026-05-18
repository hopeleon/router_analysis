"""
路由器数据采集模块
支持京东、天猫等电商平台的数据抓取
包含反爬措施：随机UA、请求延迟、Session管理、Selenium渲染
"""

import requests
import time
import random
import json
import logging
from typing import List, Dict, Optional
from bs4 import BeautifulSoup
from fake_useragent import UserAgent

# Selenium imports (optional)
try:
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.chrome.service import Service
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.common.exceptions import TimeoutException, NoSuchElementException

    # 尝试导入webdriver-manager自动管理ChromeDriver
    try:
        from webdriver_manager.chrome import ChromeDriverManager
        HAS_WEBDRIVER_MANAGER = True
    except ImportError:
        HAS_WEBDRIVER_MANAGER = False

    HAS_SELENIUM = True
except ImportError:
    HAS_SELENIUM = False
    HAS_WEBDRIVER_MANAGER = False

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class BaseScraper:
    """爬虫基类，包含通用反爬措施"""

    def __init__(self):
        self.session = requests.Session()
        self.ua = UserAgent()
        self._setup_session()

    def _setup_session(self):
        """配置Session，模拟真实浏览器"""
        self.session.headers.update({
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Cache-Control': 'max-age=0',
        })

    def _random_delay(self, min_sec: float = 1.0, max_sec: float = 3.0):
        """随机延迟，避免请求过于频繁"""
        delay = random.uniform(min_sec, max_sec)
        time.sleep(delay)

    def _get_headers(self) -> Dict:
        """获取随机User-Agent的headers"""
        return {
            'User-Agent': self.ua.random,
            'Referer': self._get_base_url(),
        }

    def _get_base_url(self) -> str:
        raise NotImplementedError

    def _request(self, url: str, params: Optional[Dict] = None, retries: int = 3) -> Optional[requests.Response]:
        """带重试机制的请求方法"""
        for attempt in range(retries):
            try:
                headers = self._get_headers()
                response = self.session.get(url, headers=headers, params=params, timeout=15)
                response.raise_for_status()
                return response
            except requests.RequestException as e:
                logger.warning(f"请求失败 (尝试 {attempt + 1}/{retries}): {e}")
                if attempt < retries - 1:
                    self._random_delay(2, 5)
        return None


class JDScraper(BaseScraper):
    """京东爬虫"""

    BASE_URL = "https://list.jd.com"
    SEARCH_URL = "https://search.jd.com/Search"

    # WiFi6路由器分类ID（京东）
    CATEGORY_ID = "737,794,870"

    def _get_base_url(self) -> str:
        return "https://www.jd.com"

    def search_routers(self, keyword: str = "WiFi6路由器", pages: int = 3) -> List[Dict]:
        """
        搜索路由器产品列表

        Args:
            keyword: 搜索关键词
            pages: 抓取页数

        Returns:
            产品列表
        """
        products = []

        for page in range(1, pages + 1):
            logger.info(f"正在抓取京东第 {page} 页...")

            params = {
                'keyword': keyword,
                'enc': 'utf-8',
                'wq': keyword,
                'page': page * 2 - 1,  # 京东分页从1开始，步长为2
                's': (page - 1) * 30 + 1,
                'click': 0,
            }

            response = self._request(self.SEARCH_URL, params=params)
            if not response:
                continue

            soup = BeautifulSoup(response.text, 'lxml')
            items = soup.select('.gl-item')

            for item in items:
                try:
                    product = self._parse_product_item(item)
                    if product:
                        products.append(product)
                except Exception as e:
                    logger.warning(f"解析产品失败: {e}")

            self._random_delay(2, 4)

        logger.info(f"京东抓取完成，共获取 {len(products)} 个产品")
        return products

    def _parse_product_item(self, item) -> Optional[Dict]:
        """解析单个产品项"""
        try:
            # 产品ID
            sku_id = item.get('data-sku', '')
            if not sku_id:
                return None

            # 产品名称
            name_elem = item.select_one('.p-name a em')
            name = name_elem.get_text(strip=True) if name_elem else ''

            # 价格
            price_elem = item.select_one('.p-price strong i')
            price = price_elem.get_text(strip=True) if price_elem else ''

            # 评论数
            comment_elem = item.select_one('.p-commit strong a')
            comments = comment_elem.get_text(strip=True) if comment_elem else '0'

            # 店铺
            shop_elem = item.select_one('.p-shop a')
            shop = shop_elem.get_text(strip=True) if shop_elem else ''

            # 产品链接
            link_elem = item.select_one('.p-name a')
            link = 'https:' + link_elem['href'] if link_elem and link_elem.get('href') else ''

            return {
                'platform': '京东',
                'product_id': sku_id,
                'name': name,
                'price': price,
                'comments': comments,
                'shop': shop,
                'link': link,
            }
        except Exception as e:
            logger.warning(f"解析产品项失败: {e}")
            return None

    def get_product_detail(self, product_id: str) -> Dict:
        """获取产品详情页的规格参数"""
        url = f"https://item.jd.com/{product_id}.html"
        response = self._request(url)

        if not response:
            return {}

        soup = BeautifulSoup(response.text, 'lxml')
        specs = {}

        # 解析规格参数表
        spec_items = soup.select('.Ptable-item li')
        for item in spec_items:
            text = item.get_text(strip=True)
            if '：' in text:
                key, value = text.split('：', 1)
                specs[key.strip()] = value.strip()

        return specs

    def get_product_reviews(self, product_id: str, max_pages: int = 5) -> List[Dict]:
        """
        获取产品评论

        Args:
            product_id: 产品ID
            max_pages: 最大抓取页数

        Returns:
            评论列表
        """
        reviews = []
        url = "https://club.jd.com/comment/productPageComments.action"

        for page in range(max_pages):
            params = {
                'productId': product_id,
                'score': 0,  # 0=全部, 1=差评, 2=中评, 3=好评
                'sortType': 5,  # 按时间排序
                'page': page,
                'pageSize': 10,
                'isShadowSku': 0,
                'fold': 1,
            }

            response = self._request(url, params=params)
            if not response:
                break

            try:
                data = response.json()
                comments = data.get('comments', [])

                if not comments:
                    break

                for comment in comments:
                    reviews.append({
                        'platform': '京东',
                        'product_id': product_id,
                        'user': comment.get('nickname', ''),
                        'content': comment.get('content', ''),
                        'score': comment.get('score', 0),
                        'time': comment.get('creationTime', ''),
                        'useful': comment.get('usefulVoteCount', 0),
                    })

            except json.JSONDecodeError:
                logger.warning(f"解析评论JSON失败: {product_id}")
                break

            self._random_delay(1, 2)

        return reviews


class JDSeleniumScraper(BaseScraper):
    """
    基于Selenium的京东爬虫
    用于处理JavaScript渲染的页面
    """

    BASE_URL = "https://list.jd.com"

    def __init__(self):
        super().__init__()
        self.driver = None

    def _init_driver(self):
        """初始化Chrome WebDriver"""
        if not HAS_SELENIUM:
            raise ImportError("Selenium未安装，请运行: pip install selenium")

        chrome_options = Options()
        # 无头模式，不显示浏览器窗口
        chrome_options.add_argument('--headless')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        # 禁用图片加载，提高速度
        chrome_options.add_argument('--blink-settings=imagesEnabled=false')
        # 设置窗口大小
        chrome_options.add_argument('--window-size=1920,1080')
        # 随机User-Agent
        chrome_options.add_argument(f'--user-agent={self.ua.random}')
        # 禁用自动化检测
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)

        # 使用webdriver-manager自动管理ChromeDriver
        if HAS_WEBDRIVER_MANAGER:
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
        else:
            self.driver = webdriver.Chrome(options=chrome_options)

        # 执行脚本隐藏webdriver属性
        self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        self.driver.implicitly_wait(10)

    def _get_base_url(self) -> str:
        return "https://www.jd.com"

    def search_routers(self, keyword: str = "WiFi6路由器", pages: int = 3) -> List[Dict]:
        """
        使用Selenium搜索路由器产品列表

        Args:
            keyword: 搜索关键词
            pages: 抓取页数

        Returns:
            产品列表
        """
        products = []

        try:
            self._init_driver()

            for page in range(1, pages + 1):
                logger.info(f"正在抓取京东第 {page} 页...")

                # 构建搜索URL
                url = f"https://search.jd.com/Search?keyword={keyword}&enc=utf-8&wq={keyword}&page={page * 2 - 1}"

                try:
                    self.driver.get(url)

                    # 等待商品列表加载
                    WebDriverWait(self.driver, 15).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, '#J_goodsList .gl-item'))
                    )

                    # 滚动页面加载更多商品
                    self._scroll_page()

                    # 解析商品列表
                    items = self.driver.find_elements(By.CSS_SELECTOR, '#J_goodsList .gl-item')
                    logger.info(f"找到 {len(items)} 个商品")

                    for item in items:
                        try:
                            product = self._parse_selenium_item(item)
                            if product:
                                products.append(product)
                        except Exception as e:
                            logger.warning(f"解析商品失败: {e}")

                except TimeoutException:
                    logger.warning(f"页面 {page} 加载超时")
                except Exception as e:
                    logger.warning(f"抓取页面 {page} 失败: {e}")

                self._random_delay(2, 4)

        except Exception as e:
            logger.error(f"Selenium初始化失败: {e}")
        finally:
            self.close()

        logger.info(f"京东抓取完成，共获取 {len(products)} 个产品")
        return products

    def _scroll_page(self):
        """滚动页面以触发懒加载"""
        for i in range(3):
            self.driver.execute_script(f"window.scrollTo(0, {(i + 1) * 800})")
            time.sleep(0.5)

    def _parse_selenium_item(self, item) -> Optional[Dict]:
        """解析Selenium元素为产品字典"""
        try:
            # 产品ID
            sku_id = item.get_attribute('data-sku') or item.get_attribute('data-pid')
            if not sku_id:
                return None

            # 产品名称
            try:
                name_elem = item.find_element(By.CSS_SELECTOR, '.p-name em')
                name = name_elem.text.strip()
            except NoSuchElementException:
                name = ''

            # 价格
            try:
                price_elem = item.find_element(By.CSS_SELECTOR, '.p-price strong i')
                price = price_elem.text.strip()
            except NoSuchElementException:
                price = ''

            # 评论数
            try:
                comment_elem = item.find_element(By.CSS_SELECTOR, '.p-commit strong a')
                comments = comment_elem.text.strip()
            except NoSuchElementException:
                comments = '0'

            # 店铺
            try:
                shop_elem = item.find_element(By.CSS_SELECTOR, '.p-shop a')
                shop = shop_elem.text.strip()
            except NoSuchElementException:
                shop = ''

            # 产品链接
            try:
                link_elem = item.find_element(By.CSS_SELECTOR, '.p-name a')
                link = link_elem.get_attribute('href')
                if link and not link.startswith('http'):
                    link = 'https:' + link
            except NoSuchElementException:
                link = ''

            return {
                'platform': '京东',
                'product_id': sku_id,
                'name': name,
                'price': price,
                'comments': comments,
                'shop': shop,
                'link': link,
            }
        except Exception as e:
            logger.warning(f"解析商品元素失败: {e}")
            return None

    def get_product_reviews(self, product_id: str, max_pages: int = 5) -> List[Dict]:
        """
        获取产品评论（使用requests，评论API不需要JS渲染）
        """
        reviews = []
        url = "https://club.jd.com/comment/productPageComments.action"

        for page in range(max_pages):
            params = {
                'productId': product_id,
                'score': 0,
                'sortType': 5,
                'page': page,
                'pageSize': 10,
                'isShadowSku': 0,
                'fold': 1,
            }

            response = self._request(url, params=params)
            if not response:
                break

            try:
                data = response.json()
                comments = data.get('comments', [])

                if not comments:
                    break

                for comment in comments:
                    reviews.append({
                        'platform': '京东',
                        'product_id': product_id,
                        'user': comment.get('nickname', ''),
                        'content': comment.get('content', ''),
                        'score': comment.get('score', 0),
                        'time': comment.get('creationTime', ''),
                        'useful': comment.get('usefulVoteCount', 0),
                    })

            except json.JSONDecodeError:
                logger.warning(f"解析评论JSON失败: {product_id}")
                break

            self._random_delay(1, 2)

        return reviews

    def close(self):
        """关闭WebDriver"""
        if self.driver:
            try:
                self.driver.quit()
            except Exception:
                pass
            self.driver = None

    def __del__(self):
        self.close()


class TmallScraper(BaseScraper):
    """天猫爬虫（天猫反爬较强，需要Selenium辅助）"""

    BASE_URL = "https://list.tmall.com"

    def _get_base_url(self) -> str:
        return "https://www.tmall.com"

    def search_routers(self, keyword: str = "WiFi6路由器", pages: int = 3) -> List[Dict]:
        """
        天猫搜索（简化版，实际可能需要Selenium）

        天猫反爬较强，这里提供基础实现
        完整实现建议使用Selenium + ChromeDriver
        """
        logger.warning("天猫反爬较强，建议使用Selenium方式抓取")
        products = []

        url = "https://list.tmall.com/search_product.htm"
        for page in range(1, pages + 1):
            params = {
                'q': keyword,
                'type': 'p',
                'style': 'g',
                'from': 'mallfp..pc_1_searchbutton',
                's': (page - 1) * 60,
            }

            response = self._request(url, params=params)
            if not response:
                continue

            soup = BeautifulSoup(response.text, 'lxml')
            items = soup.select('.product')

            for item in items:
                try:
                    product = self._parse_tmall_item(item)
                    if product:
                        products.append(product)
                except Exception as e:
                    logger.warning(f"解析天猫产品失败: {e}")

            self._random_delay(3, 6)

        return products

    def _parse_tmall_item(self, item) -> Optional[Dict]:
        """解析天猫产品项"""
        try:
            name_elem = item.select_one('.productTitle a')
            name = name_elem.get_text(strip=True) if name_elem else ''

            price_elem = item.select_one('.productPrice em')
            price = price_elem.get_text(strip=True) if price_elem else ''

            link_elem = item.select_one('.productTitle a')
            link = 'https:' + link_elem['href'] if link_elem and link_elem.get('href') else ''

            return {
                'platform': '天猫',
                'product_id': '',
                'name': name,
                'price': price,
                'comments': '',
                'shop': '',
                'link': link,
            }
        except Exception as e:
            logger.warning(f"解析天猫产品失败: {e}")
            return None


class SuningScraper(BaseScraper):
    """苏宁易购爬虫（反爬较弱，推荐使用）"""

    BASE_URL = "https://search.suning.com"

    def _get_base_url(self) -> str:
        return "https://www.suning.com"

    def search_routers(self, keyword: str = "WiFi6路由器", pages: int = 3) -> List[Dict]:
        """
        搜索苏宁易购路由器产品列表

        Args:
            keyword: 搜索关键词
            pages: 抓取页数

        Returns:
            产品列表
        """
        products = []

        for page in range(1, pages + 1):
            logger.info(f"正在抓取苏宁易购第 {page} 页...")

            # 苏宁搜索URL格式
            url = f"https://search.suning.com/{keyword}/"

            if page > 1:
                url += f"&page={page}"

            response = self._request(url)
            if not response:
                continue

            soup = BeautifulSoup(response.text, 'lxml')

            # 解析产品列表
            items = soup.select('.res-info')

            for item in items:
                try:
                    product = self._parse_suning_item(item)
                    if product:
                        products.append(product)
                except Exception as e:
                    logger.warning(f"解析苏宁产品失败: {e}")

            self._random_delay(1, 3)

        logger.info(f"苏宁易购抓取完成，共获取 {len(products)} 个产品")
        return products

    def _parse_suning_item(self, item) -> Optional[Dict]:
        """解析苏宁易购产品项"""
        try:
            # 产品名称
            name_elem = item.select_one('.title-selling-point a')
            name = name_elem.get_text(strip=True) if name_elem else ''

            # 产品链接
            link = ''
            if name_elem and name_elem.get('href'):
                link = name_elem['href']
                if not link.startswith('http'):
                    link = 'https:' + link

            # 价格（苏宁价格通过JS加载，从datasku属性提取产品ID后单独获取）
            price = ''

            # 评论数
            comment_elem = item.select_one('.info-evaluate a')
            comments = comment_elem.get_text(strip=True) if comment_elem else '0'

            # 店铺
            shop_elem = item.select_one('.store-stock a')
            shop = shop_elem.get_text(strip=True) if shop_elem else ''

            # 提取产品ID（从datasku属性或链接中）
            product_id = ''
            price_elem = item.select_one('.def-price')
            if price_elem and price_elem.get('datasku'):
                datasku = price_elem['datasku']
                product_id = datasku.split('|')[0]
            elif link:
                import re
                id_match = re.search(r'/(\d+)\.html', link)
                if id_match:
                    product_id = id_match.group(1)

            return {
                'platform': '苏宁',
                'product_id': product_id,
                'name': name,
                'price': price,
                'comments': comments,
                'shop': shop,
                'link': link,
            }
        except Exception as e:
            logger.warning(f"解析苏宁产品失败: {e}")
            return None

    def get_product_price(self, product_id: str) -> str:
        """
        获取苏宁产品价格（需要单独请求）

        Args:
            product_id: 产品ID

        Returns:
            价格字符串
        """
        try:
            # 苏宁价格API
            url = f"https://pas.suning.com/nspcsale_0_{product_id}_{product_id}_0000000000_0000000000_0000000000_0_shw_0000000000.html"

            response = self._request(url)
            if not response:
                return ''

            data = response.json()

            # 解析价格
            if 'data' in data and 'saleInfo' in data['data']:
                sale_info = data['data']['saleInfo']
                if sale_info and len(sale_info) > 0:
                    price = sale_info[0].get('salePrice', '')
                    return str(price)

            return ''
        except Exception as e:
            logger.warning(f"获取价格失败: {product_id}, {e}")
            return ''

    def get_product_reviews(self, product_id: str, max_pages: int = 5) -> List[Dict]:
        """
        获取苏宁产品评论

        Args:
            product_id: 产品ID
            max_pages: 最大抓取页数

        Returns:
            评论列表
        """
        reviews = []

        # 苏宁评论API
        url = f"https://review.suning.com/ajax/review_list_{product_id}-----s00000001-0------{max_pages}-10-----"

        for page in range(1, max_pages + 1):
            params = {
                'callback': 'reviewList',
            }

            response = self._request(url, params=params)
            if not response:
                break

            try:
                # 苏宁返回JSONP格式，需要处理
                text = response.text
                if text.startswith('reviewList('):
                    text = text[11:-2]

                data = json.loads(text)
                review_list = data.get('reviewList', [])

                if not review_list:
                    break

                for review in review_list:
                    reviews.append({
                        'platform': '苏宁',
                        'product_id': product_id,
                        'user': review.get('nickName', ''),
                        'content': review.get('content', ''),
                        'score': review.get('score', 0),
                        'time': review.get('publishTime', ''),
                        'useful': review.get('usefulCount', 0),
                    })

            except (json.JSONDecodeError, Exception) as e:
                logger.warning(f"解析苏宁评论失败: {product_id}, {e}")
                break

            self._random_delay(1, 2)

        return reviews


class ScraperFactory:
    """爬虫工厂，根据平台返回对应爬虫"""

    @staticmethod
    def get_scraper(platform: str, use_selenium: bool = True) -> BaseScraper:
        """
        获取爬虫实例

        Args:
            platform: 平台名称 (jd, tmall, suning)
            use_selenium: 是否使用Selenium（京东默认使用，因为JS渲染）

        Returns:
            爬虫实例
        """
        if platform.lower() == 'jd':
            if use_selenium and HAS_SELENIUM:
                return JDSeleniumScraper()
            return JDScraper()
        elif platform.lower() == 'tmall':
            return TmallScraper()
        elif platform.lower() == 'suning':
            return SuningScraper()
        else:
            raise ValueError(f"不支持的平台: {platform}")


if __name__ == '__main__':
    # 测试京东爬虫
    scraper = ScraperFactory.get_scraper('jd')
    products = scraper.search_routers(pages=1)
    print(json.dumps(products[:3], ensure_ascii=False, indent=2))
