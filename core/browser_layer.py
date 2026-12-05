"""
浏览器无障碍层 — 基于 Playwright 的网页自动化

原理说明：
    Playwright 是微软开源的浏览器自动化框架，支持 Chromium/Firefox/WebKit。
    它提供了：
    1. 页面导航（page.goto）
    2. DOM 操作（page.query_selector, page.locator）
    3. 模拟用户操作（click, fill, type, press）
    4. 等待机制（wait_for_selector, wait_for_load_state）
    5. 多浏览器支持（Chrome, Firefox, Safari）

    本文件将 Playwright 的页面对象封装为统一的 AccessibilityLayer 接口，
    使上层代码无需关心 Playwright 的具体 API。

    典型应用场景：
    - 抖音网页版（douyin.com）
    - 微博网页版
    - B站网页版
    - 任何社交平台的网页版

    安装依赖：
        pip install playwright
        playwright install chromium

使用示例：
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()
        layer = BrowserAccessibilityLayer(page)
        layer.navigate("https://www.douyin.com")
        layer.click_by_text("登录")
"""

import time
import logging
from typing import Optional, List

from .accessibility_layer import (
    AccessibilityLayer, AccessibilityNode, NodeType
)

logger = logging.getLogger(__name__)


class BrowserAccessibilityLayer(AccessibilityLayer):
    """
    浏览器无障碍层

    将 Playwright 页面对象封装为统一的 AccessibilityLayer 接口。
    所有操作都通过 Playwright 的 page 对象执行。

    支持的浏览器：
    - Chromium（Chrome/Edge）— 推荐
    - Firefox
    - WebKit（Safari）
    """

    def __init__(self, page):
        """
        初始化浏览器无障碍层

        参数:
            page: Playwright 页面对象（sync_playwright.page 或 async_playwright.page）
        """
        self.page = page

    def navigate(self, url: str) -> bool:
        """
        导航到指定 URL

        原理：
            Playwright 的 page.goto() 加载网页并等待页面达到稳定状态。
            headless=False 时会显示浏览器窗口，可观察自动化过程。

        参数:
            url: 目标 URL

        返回:
            是否成功导航
        """
        try:
            logger.info(f"导航到: {url}")
            self.page.goto(url, wait_until="networkidle", timeout=30000)
            return True
        except Exception as e:
            logger.error(f"导航失败: {e}")
            return False

    def get_root_nodes(self) -> List[AccessibilityNode]:
        """
        获取当前页面的所有可见元素

        原理：
            通过 page.query_selector_all() 获取页面元素列表。
            遍历元素，提取文本、标签、位置等信息，构建节点树。

        返回:
            页面根节点列表
        """
        nodes = []
        try:
            # 获取所有可见元素
            elements = self.page.query_selector_all("*")
            for el in elements:
                try:
                    # 跳过隐藏元素
                    if not el.is_visible():
                        continue

                    # 获取元素信息
                    text = el.inner_text() if el.inner_text() else ""
                    tag = el.evaluate("e => e.tagName.toLowerCase()")
                    el_id = el.get_attribute("id") or ""
                    class_name = el.get_attribute("class") or ""

                    # 获取位置
                    box = el.bounding_box()
                    if box is None:
                        continue

                    # 获取属性
                    attrs = {}
                    for attr in ["data-testid", "aria-label", "role", "name"]:
                        val = el.get_attribute(attr)
                        if val:
                            attrs[attr] = val

                    # 判断是否可点击
                    clickable = tag in ("button", "a", "input", "select") or attrs.get("role") == "button"

                    node = AccessibilityNode(
                        text=text[:100],  # 截断长文本
                        tag_name=tag,
                        id=el_id,
                        bounds=(int(box["x"]), int(box["y"]), int(box["x"] + box["width"]), int(box["y"] + box["height"])),
                        clickable=clickable,
                        visible=True,
                        attributes=attrs,
                        node_type=self._classify_node(tag, attrs),
                    )
                    nodes.append(node)

                except Exception:
                    # 跳过无法获取信息的元素
                    continue

        except Exception as e:
            logger.error(f"获取页面节点失败: {e}")

        return nodes

    def _classify_node(self, tag: str, attrs: dict) -> NodeType:
        """根据标签名和属性判断节点类型"""
        if tag == "button":
            return NodeType.BUTTON
        elif tag == "input":
            return NodeType.INPUT
        elif tag == "a":
            return NodeType.LINK
        elif tag in ("div", "span", "p"):
            return NodeType.TEXT
        elif tag == "img":
            return NodeType.IMAGE
        elif tag in ("ul", "ol", "table", "section"):
            return NodeType.CONTAINER
        return NodeType.UNKNOWN

    def click(self, x: int, y: int) -> bool:
        """在指定坐标点击"""
        try:
            self.page.mouse.click(x, y)
            return True
        except Exception as e:
            logger.error(f"点击失败: {e}")
            return False

    def click_element(self, node: AccessibilityNode) -> bool:
        """点击指定节点（通过 Playwright locator）"""
        try:
            # 通过文本查找并点击
            if node.text:
                locator = self.page.get_by_text(node.text, exact=False).first
                if locator.is_visible():
                    locator.click()
                    return True

            # 通过选择器点击
            if node.attributes.get("data-testid"):
                locator = self.page.get_by_test_id(node.attributes["data-testid"])
                locator.click()
                return True

            # 通过坐标点击
            x, y = node.center
            return self.click(x, y)

        except Exception as e:
            logger.error(f"点击元素失败: {e}")
            return False

    def swipe(self, start_x: int, start_y: int, end_x: int, end_y: int, duration_ms: int = 300) -> bool:
        """
        执行滑动手势（模拟鼠标拖拽）

        原理：
            Playwright 没有直接的 swipe API，
            通过 mouse.move + mouse.down + mouse.up 组合实现。
            用于模拟页面滚动或元素拖拽。
        """
        try:
            # 移动到起始位置
            self.page.mouse.move(start_x, start_y)
            self.page.mouse.down()

            # 分步移动模拟真实滑动
            steps = 10
            for i in range(1, steps + 1):
                progress = i / steps
                x = int(start_x + (end_x - start_x) * progress)
                y = int(start_y + (end_y - start_y) * progress)
                self.page.mouse.move(x, y)
                time.sleep(duration_ms / (1000 * steps))

            self.page.mouse.up()
            return True

        except Exception as e:
            logger.error(f"滑动失败: {e}")
            return False

    def input_text(self, x: int, y: int, text: str) -> bool:
        """在指定位置输入文本"""
        try:
            self.page.mouse.click(x, y)
            time.sleep(0.3)
            self.page.keyboard.type(text, delay=50)  # 每字符延迟 50ms
            return True
        except Exception as e:
            logger.error(f"输入文本失败: {e}")
            return False

    def find_nodes_by_text(self, text: str) -> List[AccessibilityNode]:
        """通过文本查找节点"""
        nodes = []
        try:
            elements = self.page.get_by_text(text, exact=False)
            count = elements.count()
            for i in range(count):
                el = elements.nth(i)
                if el.is_visible():
                    box = el.bounding_box()
                    if box:
                        node = AccessibilityNode(
                            text=text,
                            tag_name="",
                            bounds=(int(box["x"]), int(box["y"]),
                                    int(box["x"] + box["width"]), int(box["y"] + box["height"])),
                            clickable=True,
                            visible=True,
                        )
                        nodes.append(node)
        except Exception as e:
            logger.error(f"查找文本失败: {e}")
        return nodes

    def find_nodes_by_selector(self, selector: str) -> List[AccessibilityNode]:
        """通过 CSS 选择器查找节点"""
        nodes = []
        try:
            elements = self.page.query_selector_all(selector)
            for el in elements:
                if el.is_visible():
                    box = el.bounding_box()
                    if box:
                        node = AccessibilityNode(
                            text=(el.inner_text() or "")[:100],
                            tag_name="",
                            bounds=(int(box["x"]), int(box["y"]),
                                    int(box["x"] + box["width"]), int(box["y"] + box["height"])),
                            clickable=True,
                            visible=True,
                        )
                        nodes.append(node)
        except Exception as e:
            logger.error(f"查找选择器失败: {e}")
        return nodes

    def wait_for_text(self, text: str, timeout_ms: int = 5000) -> Optional[AccessibilityNode]:
        """等待指定文本出现"""
        try:
            locator = self.page.get_by_text(text, exact=False).first
            locator.wait_for(state="visible", timeout=timeout_ms)

            box = locator.bounding_box()
            if box:
                return AccessibilityNode(
                    text=text,
                    bounds=(int(box["x"]), int(box["y"]),
                            int(box["x"] + box["width"]), int(box["y"] + box["height"])),
                    clickable=True,
                )
        except Exception:
            pass
        return None

    def close_popup(self) -> bool:
        """
        关闭弹窗

        原理：
            网页弹窗常见关闭方式：
            1. 点击关闭按钮（X 图标或"关闭"文本）
            2. 点击"暂不"/"以后再说"按钮
            3. 点击弹窗外的遮罩区域
            4. 发送 ESC 键

        返回:
            是否成功关闭
        """
        # 尝试点击关闭按钮
        for text in ["关闭", "暂不", "以后再说", "跳过", "×", "✕"]:
            try:
                btn = self.page.get_by_text(text, exact=False).first
                if btn.is_visible():
                    btn.click()
                    logger.info(f"点击关闭按钮: '{text}'")
                    return True
            except Exception:
                continue

        # 尝试点击关闭图标（常见 class）
        for selector in [".close-btn", ".modal-close", ".popup-close", ".dialog-close"]:
            try:
                btn = self.page.query_selector(selector)
                if btn and btn.is_visible():
                    btn.click()
                    logger.info(f"点击关闭图标: {selector}")
                    return True
            except Exception:
                continue

        # 发送 ESC 键
        try:
            self.page.keyboard.press("Escape")
            logger.info("发送 ESC 键关闭弹窗")
            return True
        except Exception:
            pass

        logger.warning("未找到弹窗关闭方式")
        return False
