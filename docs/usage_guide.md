# 使用说明文档

## ⚠️ 重要声明

本项目是一个**教育框架**，用于学习电脑端/网页端自动化技术的架构原理。

### 合法使用范围
- ✅ 个人学习自动化技术原理
- ✅ 无障碍功能测试
- ✅ 个人效率工具开发
- ✅ 学术研究和技术分析

### 禁止使用范围
- ❌ 大规模自动化刷量（点赞、评论、关注）
- ❌ 垃圾信息发送
- ❌ 冒充真人进行欺诈
- ❌ 违反平台用户协议的操作
- ❌ 任何可能损害他人权益的行为

### 平台协议提醒
抖音、微博、微信等平台的用户协议通常明确禁止使用自动化脚本。使用自动化操作可能导致账号被封禁。

---

## 环境准备

### 浏览器模式（Playwright）

```bash
pip install playwright
playwright install chromium
```

### 桌面模式（pyautogui + pywinauto）

```bash
pip install pyautogui pywinauto pillow
```

---

## 架构说明

### 分层架构

```
用户配置
   ↓
Platform Adapter（平台适配器）  ← 抖音网页版 / 抖音桌面版 / 通用网页
   ↓
Action Engine（动作引擎）        ← 执行点击、滑动、输入
   ↓
Event Listener（事件监听器）     ← 检测弹窗、验证
   ↓
Accessibility Layer（无障碍层）  ← 浏览器层（Playwright）/ 桌面层（pyautogui）
```

### 核心组件

| 组件 | 职责 | 关键文件 |
|------|------|----------|
| 无障碍层 | 与浏览器/桌面系统交互 | `core/accessibility_layer.py` |
| 浏览器层 | Playwright 封装 | `core/browser_layer.py` |
| 桌面层 | pyautogui/pywinauto 封装 | `core/desktop_layer.py` |
| 动作引擎 | 执行原子操作，管理重试 | `core/action_engine.py` |
| 事件监听器 | 检测弹窗和界面变化 | `core/event_listener.py` |
| 平台适配器 | 封装平台差异 | `platforms/*.py` |

---

## 使用示例

### 示例1：抖音网页版自动化

```python
from playwright.sync_api import sync_playwright
from core.browser_layer import BrowserAccessibilityLayer
from platforms.douyin_adapter import DouyinWebAdapter

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    page = browser.new_page()
    layer = BrowserAccessibilityLayer(page)

    adapter = DouyinWebAdapter(layer)

    # 导航到抖音网页版
    layer.navigate("https://www.douyin.com")

    # 浏览10个视频
    adapter.browse_feed(count=10)

    # 点赞当前视频
    adapter.like_current_video()

    # 发表评论
    adapter.post_comment("这个视频真好看！")

    browser.close()
```

### 示例2：抖音桌面版自动化

```python
from core.desktop_layer import DesktopAccessibilityLayer
from platforms.douyin_desktop_adapter import DouyinDesktopAdapter

# 启动抖音桌面版
layer = DesktopAccessibilityLayer()
layer.launch_app(r"C:\Program Files\抖音\抖音.exe")

adapter = DouyinDesktopAdapter(layer)

# 浏览视频
adapter.browse_feed(count=10)

# 点赞
adapter.like_current_video()

# 发表评论
adapter.post_comment("桌面版体验不错！")
```

### 示例3：通用网页平台

```python
from playwright.sync_api import sync_playwright
from core.browser_layer import BrowserAccessibilityLayer
from platforms.web_adapter import WebPlatformAdapter

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    page = browser.new_page()
    layer = BrowserAccessibilityLayer(page)

    adapter = WebPlatformAdapter(layer)

    # 导航到任意社交平台
    layer.navigate("https://weibo.com")

    # 浏览、点赞、评论
    adapter.browse_feed(count=5)
    adapter.like_current_content()
    adapter.post_comment("支持！")

    browser.close()
```

---

## 扩展指南

### 添加新平台（网页版）

1. 继承 `PlatformAdapter` 基类
2. 实现所有抽象方法
3. 在适配器工厂中注册

```python
class MyPlatformAdapter(PlatformAdapter):
    def get_platform_name(self):
        return "我的平台"

    def browse_feed(self, count=10):
        # 实现浏览逻辑
        pass

    # ... 其他方法
```

### 添加新平台（桌面版）

```python
class MyDesktopAdapter(PlatformAdapter):
    def __init__(self, layer, config=None):
        super().__init__(layer, config)
        # 桌面版特有初始化

    def get_platform_name(self):
        return "我的桌面应用"
```

### 自定义弹窗处理

```python
def my_popup_handler(event, engine):
    for node in event.nodes:
        if "关闭" in node.text:
            engine.click_node(node)
            break

listener.on_event(EventType.POPUP_APPEARED, my_popup_handler)
```

---

## 技术限制

1. **平台更新**：网页/应用 UI 更新可能导致选择器失效
2. **反自动化检测**：平台可能检测并阻止自动化操作
3. **验证码**：滑块验证、短信验证码等无法自动绕过
4. **性能**：轮询监控消耗 CPU 和内存
5. **兼容性**：不同浏览器版本、系统分辨率可能有差异
6. **桌面应用**：桌面自动化依赖控件识别，部分应用可能无法识别

---

## 学习路径

1. 阅读 `core/accessibility_layer.py` 理解无障碍层接口
2. 阅读 `core/browser_layer.py` 理解浏览器自动化（Playwright）
3. 阅读 `core/desktop_layer.py` 理解桌面自动化（pyautogui）
4. 阅读 `core/action_engine.py` 理解操作执行流程
5. 阅读 `core/event_listener.py` 理解事件检测机制
6. 阅读 `platforms/douyin_adapter.py` 理解抖音网页版适配器
7. 阅读 `platforms/douyin_desktop_adapter.py` 理解抖音桌面版适配器
8. 尝试实现自己的平台适配器
