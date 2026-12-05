"""
平台适配器抽象基类

原理说明：
    不同平台（抖音网页版、微信网页版、桌面应用等）的 UI 结构、交互方式各不相同。
    适配器模式（Adapter Pattern）将平台差异封装在适配器中，
    上层代码通过统一接口操作不同平台。

    架构：
        ActionEngine（动作引擎）
            ↓ 调用统一接口
        PlatformAdapter（平台适配器）← 封装平台差异
            ↓ 调用底层 API
        AccessibilityLayer（无障碍层）

    添加新平台时，只需：
    1. 实现 PlatformAdapter 子类
    2. 注册到适配器工厂
    3. 无需修改上层代码

    两种底层模式：
    - 浏览器模式：BrowserAccessibilityLayer（Playwright）
    - 桌面模式：DesktopAccessibilityLayer（pyautogui/pywinauto）
"""

from abc import ABC, abstractmethod
from typing import Optional
from .accessibility_layer import AccessibilityLayer, AccessibilityNode
from .action_engine import ActionEngine, ActionResult
from .event_listener import EventListener, EventType, UIEvent


class PlatformAdapter(ABC):
    """
    平台适配器抽象基类

    每个平台实现一个适配器子类，
    提供该平台特有的操作逻辑。

    子类需要实现：
    - 获取平台特有的 UI 元素（如评论按钮、点赞按钮）
    - 封装平台特有的交互流程（如发表评论的步骤）
    - 处理平台特有的弹窗和验证
    """

    def __init__(self, accessibility_layer: AccessibilityLayer, config: Optional[dict] = None):
        self.layer = accessibility_layer
        self.engine = ActionEngine(accessibility_layer, config)
        self.listener = EventListener(accessibility_layer)
        self.config = config or {}

    @abstractmethod
    def get_platform_name(self) -> str:
        """返回平台名称"""
        pass

    @abstractmethod
    def browse_feed(self, count: int = 10) -> ActionResult:
        """浏览内容（滑动浏览信息流）"""
        pass

    @abstractmethod
    def like_current_content(self) -> ActionResult:
        """点赞当前内容"""
        pass

    @abstractmethod
    def open_comments(self) -> ActionResult:
        """打开评论区"""
        pass

    @abstractmethod
    def post_comment(self, text: str) -> ActionResult:
        """发表评论"""
        pass

    @abstractmethod
    def open_private_messages(self) -> ActionResult:
        """打开私信列表"""
        pass

    @abstractmethod
    def send_private_message(self, user: str, text: str) -> ActionResult:
        """发送私信"""
        pass

    def setup_popup_handler(self):
        """设置弹窗自动处理"""
        from .event_listener import dismiss_popup_handler

        self.listener.on_event(EventType.POPUP_APPEARED,
                               lambda e: dismiss_popup_handler(e, self.engine))

    def start(self):
        """启动平台适配器"""
        self.setup_popup_handler()
        logger.info(f"平台适配器已启动: {self.get_platform_name()}")

    def stop(self):
        """停止平台适配器"""
        self.listener.stop_monitoring()
        logger.info(f"平台适配器已停止: {self.get_platform_name()}")
