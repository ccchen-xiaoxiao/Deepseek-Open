"""
无障碍层抽象 — 电脑端/网页端自动化框架的基础层

原理说明：
    电脑端自动化与 Android 自动化的核心区别：
    1. 网页自动化：通过浏览器自动化工具（Playwright/Puppeteer）操控 DOM
    2. 桌面应用自动化：通过系统 API 操控窗口控件（如 pywinauto、pyautogui）

    本框架支持两种模式：
    - 浏览器模式：通过 Playwright 控制网页 DOM，等价于"网页自动化"
    - 桌面模式：通过 pyautogui 控制桌面应用，等价于"电脑版 APP 自动化"

    架构选择：
    - 抖音网页版 → 浏览器模式（Playwright）
    - 抖音电脑版（PC客户端）→ 桌面模式（pyautogui + 窗口识别）
    - 任何社交平台网页版 → 浏览器模式

    关键技术：
    - Playwright：微软开源的浏览器自动化框架，支持 Chromium/Firefox/WebKit
    - pyautogui：Python 桌面 GUI 自动化库，通过截屏/坐标/图像识别操控
    - pywinauto：Windows 桌面应用自动化，通过控件树操控（比 pyautogui 更精确）

    使用方式（浏览器模式）：
        layer = BrowserAccessibilityLayer(page=playwright_page)
        layer.click_by_text("登录")
        layer.fill_input("用户名", "myuser")

    使用方式（桌面模式）：
        layer = DesktopAccessibilityLayer(app_window=douyin_window)
        layer.click_by_text("点赞")
        layer.swipe_up()
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from enum import Enum


class NodeType(Enum):
    """UI 节点类型枚举"""
    BUTTON = "button"
    TEXT = "text"
    INPUT = "input"
    LINK = "link"
    IMAGE = "image"
    CONTAINER = "container"
    UNKNOWN = "unknown"


@dataclass
class AccessibilityNode:
    """
    UI 节点数据结构

    浏览器模式：对应 DOM Element
    桌面模式：对应窗口控件（pywinauto 的 WindowSpecification）

    每个节点包含：
    - text: 节点上的文本内容
    - tag_name: 标签名（浏览器模式，如 "div"/"button"）或控件类名（桌面模式）
    - id: 节点 ID 或控件 automation_id
    - bounds: 节点在屏幕上的坐标范围 (left, top, right, bottom)
    - clickable: 是否可点击
    - visible: 是否可见
    - attributes: 额外属性（如 data-testid, aria-label 等）
    """
    text: str = ""
    tag_name: str = ""
    id: str = ""
    bounds: tuple = (0, 0, 0, 0)  # (left, top, right, bottom)
    clickable: bool = False
    visible: bool = True
    attributes: Dict[str, str] = field(default_factory=dict)
    children: List['AccessibilityNode'] = field(default_factory=list)
    node_type: NodeType = NodeType.UNKNOWN

    @property
    def center(self) -> tuple:
        """返回节点中心点坐标 (x, y)"""
        left, top, right, bottom = self.bounds
        return ((left + right) // 2, (top + bottom) // 2)

    def find_by_text(self, target_text: str) -> Optional['AccessibilityNode']:
        """递归查找包含指定文本的节点"""
        if target_text in self.text:
            return self
        for child in self.children:
            result = child.find_by_text(target_text)
            if result:
                return result
        return None

    def find_by_selector(self, css_selector: str) -> Optional['AccessibilityNode']:
        """通过 CSS 选择器查找（浏览器模式）"""
        if self.attributes.get('data-testid') == css_selector:
            return self
        for child in self.children:
            result = child.find_by_selector(css_selector)
            if result:
                return result
        return None


class AccessibilityLayer(ABC):
    """
    无障碍层抽象基类

    浏览器模式（BrowserAccessibilityLayer）：
        通过 Playwright 页面对象操控 DOM
        优势：精确、稳定、可跨浏览器
        适用：抖音网页版、微博网页版、任何网页平台

    桌面模式（DesktopAccessibilityLayer）：
        通过 pywinauto/pyautogui 操控桌面应用窗口
        优势：支持非浏览器应用（如抖音 PC 客户端）
        适用：电脑版抖音、微信电脑版等桌面应用

    使用方式（浏览器模式）：
        layer = BrowserAccessibilityLayer(page=page)
        layer.click_by_text("登录")
        layer.fill_input("用户名", "myuser")

    使用方式（桌面模式）：
        layer = DesktopAccessibilityLayer()
        layer.click_by_text("点赞")
        layer.swipe_up()
    """

    @abstractmethod
    def get_root_nodes(self) -> List[AccessibilityNode]:
        """
        获取当前界面的根节点列表

        浏览器模式：遍历 DOM 树获取所有可见元素
        桌面模式：遍历窗口控件树获取所有可见控件
        """
        pass

    @abstractmethod
    def click(self, x: int, y: int) -> bool:
        """
        在指定坐标执行点击操作

        浏览器模式：page.mouse.click(x, y)
        桌面模式：pyautogui.click(x, y)
        """
        pass

    @abstractmethod
    def click_element(self, node: AccessibilityNode) -> bool:
        """
        点击指定节点

        浏览器模式：node.element.click()
        桌面模式：通过控件引用 click()
        """
        pass

    @abstractmethod
    def swipe(self, start_x: int, start_y: int, end_x: int, end_y: int, duration_ms: int = 300) -> bool:
        """
        执行滑动手势

        浏览器模式：page.mouse.move() + page.mouse.down() + page.mouse.up()
        桌面模式：pyautogui.dragTo()
        """
        pass

    @abstractmethod
    def input_text(self, x: int, y: int, text: str) -> bool:
        """
        在指定位置输入文本

        浏览器模式：page.keyboard.type(text)
        桌面模式：pyautogui.typewrite(text)
        """
        pass

    @abstractmethod
    def find_nodes_by_text(self, text: str) -> List[AccessibilityNode]:
        """在当前界面查找所有包含指定文本的节点"""
        pass

    @abstractmethod
    def find_nodes_by_selector(self, selector: str) -> List[AccessibilityNode]:
        """
        通过 CSS 选择器查找节点（浏览器模式）

        桌面模式下 selector 可映射为控件类名/automation_id
        """
        pass

    @abstractmethod
    def wait_for_text(self, text: str, timeout_ms: int = 5000) -> Optional[AccessibilityNode]:
        """等待指定文本节点出现"""
        pass

    @abstractmethod
    def close_popup(self) -> bool:
        """
        关闭当前弹窗

        浏览器模式：查找关闭按钮并点击
        桌面模式：查找关闭按钮或发送 ESC 键
        """
        pass

    @abstractmethod
    def navigate(self, url: str) -> bool:
        """
        导航到指定 URL（仅浏览器模式支持）

        桌面模式下忽略此方法
        """
        pass
