"""
桌面无障碍层 — 基于 pyautogui/pywinauto 的桌面应用自动化

原理说明：
    桌面应用自动化与网页自动化的核心区别：
    1. 桌面应用没有 DOM，通过操作系统的窗口/控件 API 操控
    2. 需要识别桌面窗口和控件树
    3. 坐标系统基于屏幕像素

    本框架使用两种技术组合：
    - pywinauto：通过 Windows UI Automation API 操控控件（精确）
    - pyautogui：通过截屏/坐标/图像识别操控（通用）

    适用场景：
    - 抖音电脑版（PC客户端）
    - 微信电脑版
    - QQ电脑版
    - 任何 Windows 桌面应用

    安装依赖：
        pip install pyautogui pywinauto pillow

    使用示例：
        layer = DesktopAccessibilityLayer()
        layer.launch_app(r"C:\Program Files\抖音\抖音.exe")
        layer.click_by_text("点赞")
        layer.swipe_up()
"""

import time
import subprocess
import logging
from typing import Optional, List

from .accessibility_layer import (
    AccessibilityLayer, AccessibilityNode, NodeType
)

logger = logging.getLogger(__name__)


class DesktopAccessibilityLayer(AccessibilityLayer):
    """
    桌面无障碍层

    通过 pywinauto 操控桌面应用窗口控件，
    通过 pyautogui 执行坐标级别的鼠标键盘操作。

    工作模式：
    1. 启动目标应用
    2. 连接到应用窗口
    3. 通过控件树定位 UI 元素
    4. 执行点击、输入等操作
    """

    def __init__(self, app_path: str = "", app_name: str = ""):
        """
        初始化桌面无障碍层

        参数:
            app_path: 应用可执行文件路径（用于启动应用）
            app_name: 应用窗口标题（用于查找已运行的应用）
        """
        self.app_path = app_path
        self.app_name = app_name
        self.window = None
        self._app = None

        # 延迟导入，避免未安装时崩溃
        self._pywinauto = None
        self._pyautogui = None

    def _ensure_imports(self):
        """确保依赖已导入"""
        if self._pywinauto is None:
            try:
                import pywinauto
                self._pywinauto = pywinauto
            except ImportError:
                logger.error("pywinauto 未安装，请运行: pip install pywinauto")

        if self._pyautogui is None:
            try:
                import pyautogui
                self._pyautogui = pyautogui
            except ImportError:
                logger.error("pyautogui 未安装，请运行: pip install pyautogui")

    def launch_app(self, app_path: str, timeout: int = 10) -> bool:
        """
        启动桌面应用

        原理：
            1. 通过 subprocess 启动应用进程
            2. 等待应用窗口出现
            3. 连接到应用窗口

        参数:
            app_path: 可执行文件路径
            timeout: 等待窗口出现的超时时间（秒）

        返回:
            是否成功启动
        """
        self._ensure_imports()
        if not self._pywinauto or not self._pyautogui:
            return False

        try:
            logger.info(f"启动应用: {app_path}")
            self._app = self._pywinauto.Application(backend="uia").start(app_path)
            time.sleep(2)  # 等待应用初始化

            # 查找主窗口
            self.window = self._app.window(title_re=".*")
            self.window.wait('visible', timeout=timeout)

            logger.info(f"应用已启动: {self.window.window_text()}")
            return True

        except Exception as e:
            logger.error(f"启动应用失败: {e}")
            return False

    def connect_to_app(self, window_title: str, timeout: int = 10) -> bool:
        """
        连接到已运行的应用窗口

        参数:
            window_title: 窗口标题（支持部分匹配）
            timeout: 超时时间（秒）

        返回:
            是否成功连接
        """
        self._ensure_imports()
        if not self._pywinauto:
            return False

        try:
            self._app = self._pywinauto.Application(backend="uia").connect(title_re=window_title)
            self.window = self._app.window(title_re=window_title)
            self.window.wait('visible', timeout=timeout)

            logger.info(f"已连接到窗口: {window_title}")
            return True

        except Exception as e:
            logger.error(f"连接窗口失败: {e}")
            return False

    def get_root_nodes(self) -> List[AccessibilityNode]:
        """
        获取当前窗口的控件树

        原理：
            通过 pywinauto 的 window.children() 遍历控件树。
            每个控件包含文本、类名、位置等信息。

        返回:
            控件节点列表
        """
        self._ensure_imports()
        if not self._pywinauto or self.window is None:
            return []

        nodes = []
        try:
            # 获取窗口的所有子控件
            controls = self.window.descendants()
            for ctrl in controls:
                try:
                    # 获取控件信息
                    text = ctrl.window_text() or ""
                    class_name = ctrl.element_info.class_name or ""
                    ctrl_id = ctrl.element_info.control_id or ""

                    # 获取位置
                    rect = ctrl.rectangle()
                    if rect is None:
                        continue

                    node = AccessibilityNode(
                        text=text[:100],
                        tag_name=class_name,
                        id=ctrl_id,
                        bounds=(rect.left, rect.top, rect.right, rect.bottom),
                        clickable=ctrl.is_enabled(),
                        visible=ctrl.is_visible(),
                        node_type=self._classify_control(class_name),
                    )
                    nodes.append(node)

                except Exception:
                    continue

        except Exception as e:
            logger.error(f"获取控件树失败: {e}")

        return nodes

    def _classify_control(self, class_name: str) -> NodeType:
        """根据控件类名判断节点类型"""
        if "Button" in class_name:
            return NodeType.BUTTON
        elif "Edit" in class_name:
            return NodeType.INPUT
        elif "Text" in class_name:
            return NodeType.TEXT
        elif "Image" in class_name:
            return NodeType.IMAGE
        elif "List" in class_name or "Tree" in class_name:
            return NodeType.CONTAINER
        return NodeType.UNKNOWN

    def click(self, x: int, y: int) -> bool:
        """在指定坐标点击"""
        self._ensure_imports()
        if not self._pyautogui:
            return False

        try:
            self._pyautogui.click(x, y)
            return True
        except Exception as e:
            logger.error(f"点击失败: {e}")
            return False

    def click_element(self, node: AccessibilityNode) -> bool:
        """点击指定控件"""
        try:
            if self.window and node.text:
                # 通过 pywinauto 点击控件
                ctrl = self.window.child_window(title=node.text)
                if ctrl.exists():
                    ctrl.click()
                    return True

            # 回退到坐标点击
            x, y = node.center
            return self.click(x, y)

        except Exception as e:
            logger.error(f"点击元素失败: {e}")
            return False

    def swipe(self, start_x: int, start_y: int, end_x: int, end_y: int, duration_ms: int = 300) -> bool:
        """
        执行滑动手势

        原理：
            pyautogui 没有直接的 swipe API，
            通过 mouseDown + mouseMove + mouseUp 组合实现。
        """
        self._ensure_imports()
        if not self._pyautogui:
            return False

        try:
            self._pyautogui.moveTo(start_x, start_y)
            self._pyautogui.mouseDown()

            # 分步移动模拟真实滑动
            steps = 10
            for i in range(1, steps + 1):
                progress = i / steps
                x = int(start_x + (end_x - start_x) * progress)
                y = int(start_y + (end_y - start_y) * progress)
                self._pyautogui.moveTo(x, y)
                time.sleep(duration_ms / (1000 * steps))

            self._pyautogui.mouseUp()
            return True

        except Exception as e:
            logger.error(f"滑动失败: {e}")
            return False

    def input_text(self, x: int, y: int, text: str) -> bool:
        """在指定位置输入文本"""
        self._ensure_imports()
        if not self._pyautogui:
            return False

        try:
            self._pyautogui.click(x, y)
            time.sleep(0.3)
            self._pyautogui.typewrite(text, interval=0.05)
            return True
        except Exception as e:
            logger.error(f"输入文本失败: {e}")
            return False

    def find_nodes_by_text(self, text: str) -> List[AccessibilityNode]:
        """通过文本查找控件"""
        nodes = []
        self._ensure_imports()
        if not self._pywinauto or self.window is None:
            return nodes

        try:
            controls = self.window.descendants()
            for ctrl in controls:
                try:
                    ctrl_text = ctrl.window_text() or ""
                    if text in ctrl_text and ctrl.is_visible():
                        rect = ctrl.rectangle()
                        if rect:
                            node = AccessibilityNode(
                                text=ctrl_text[:100],
                                bounds=(rect.left, rect.top, rect.right, rect.bottom),
                                clickable=True,
                            )
                            nodes.append(node)
                except Exception:
                    continue
        except Exception as e:
            logger.error(f"查找文本失败: {e}")

        return nodes

    def find_nodes_by_selector(self, selector: str) -> List[AccessibilityNode]:
        """
        通过控件类名/ID 查找（桌面模式下映射为控件属性）
        """
        nodes = []
        self._ensure_imports()
        if not self._pywinauto or self.window is None:
            return nodes

        try:
            controls = self.window.descendants(class_name=selector)
            for ctrl in controls:
                if ctrl.is_visible():
                    rect = ctrl.rectangle()
                    if rect:
                        node = AccessibilityNode(
                            text=(ctrl.window_text() or "")[:100],
                            bounds=(rect.left, rect.top, rect.right, rect.bottom),
                            clickable=True,
                        )
                        nodes.append(node)
        except Exception as e:
            logger.error(f"查找控件失败: {e}")

        return nodes

    def wait_for_text(self, text: str, timeout_ms: int = 5000) -> Optional[AccessibilityNode]:
        """等待指定文本出现"""
        deadline = time.time() + timeout_ms / 1000.0
        while time.time() < deadline:
            nodes = self.find_nodes_by_text(text)
            if nodes:
                return nodes[0]
            time.sleep(0.5)
        return None

    def close_popup(self) -> bool:
        """
        关闭弹窗

        原理：
            桌面应用弹窗常见关闭方式：
            1. 点击关闭按钮
            2. 发送 ESC 键
            3. 点击弹窗外区域
        """
        self._ensure_imports()
        if not self._pyautogui:
            return False

        # 尝试点击关闭按钮
        for text in ["关闭", "暂不", "以后再说", "跳过"]:
            nodes = self.find_nodes_by_text(text)
            if nodes:
                self.click_element(nodes[0])
                logger.info(f"点击关闭按钮: '{text}'")
                return True

        # 发送 ESC 键
        try:
            self._pyautogui.press('escape')
            logger.info("发送 ESC 键关闭弹窗")
            return True
        except Exception:
            pass

        logger.warning("未找到弹窗关闭方式")
        return False

    def navigate(self, url: str) -> bool:
        """桌面模式不支持 URL 导航"""
        logger.warning("桌面模式不支持 navigate，请使用 launch_app/connect_to_app")
        return False

    def bring_window_to_front(self) -> bool:
        """将应用窗口置于前台"""
        if self.window:
            try:
                self.window.set_focus()
                return True
            except Exception:
                pass
        return False
