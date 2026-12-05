# 自动化原理框架 — 电脑端/网页端教育演示项目

> 本项目用于教学目的，演示**电脑端/网页端**无障碍自动化的架构原理。
>
> ⚠️ **重要声明**：
> - 本代码仅用于学习自动化技术原理和架构设计
> - 实际部署到任何平台前，必须遵守该平台的用户协议和服务条款
> - 自动化操作可能违反平台规则，导致账号被封禁
> - 请仅用于个人学习和合法场景（如无障碍测试、个人效率工具）
> - 不得用于大规模刷量、垃圾信息、欺诈等违规行为
>
> 平台方（如抖音、微博等）的用户协议通常禁止自动化脚本操作。
> 本项目不针对任何特定平台提供可直接运行的自动化脚本。

---

## 项目结构

```
auto-access-framework/
├── README.md                          # 本文件
├── core/
│   ├── __init__.py
│   ├── accessibility_layer.py         # 无障碍层抽象（核心接口）
│   ├── browser_layer.py              # 浏览器无障碍层（Playwright）
│   ├── desktop_layer.py              # 桌面无障碍层（pyautogui/pywinauto）
│   ├── action_engine.py             # 动作引擎（点击/滑动/输入）
│   ├── event_listener.py            # 事件监听器（弹窗检测）
│   └── platform_adapter.py          # 平台适配器抽象基类
├── platforms/
│   ├── __init__.py
│   ├── douyin_adapter.py             # 抖音网页版适配器
│   ├── douyin_desktop_adapter.py     # 抖音桌面版适配器
│   └── web_adapter.py               # 通用网页平台适配器
├── config/
│   └── example_config.yaml          # 配置示例
└── docs/
    └── usage_guide.md               # 使用说明文档
```

---

## 核心原理说明

### 自动化技术的分层架构

```
┌─────────────────────────────────────────┐
│           用户配置 / 任务定义              │  ← 用户层：定义"做什么"
├─────────────────────────────────────────┤
│         Platform Adapter（平台适配器）    │  ← 适配层：各平台差异封装
├─────────────────────────────────────────┤
│         Action Engine（动作引擎）         │  ← 执行层：点击/滑动/输入
├─────────────────────────────────────────┤
│      Event Listener（事件监听器）         │  ← 感知层：检测弹窗/验证
├─────────────────────────────────────────┤
│    Accessibility Layer（无障碍层）        │  ← 基础层：浏览器/桌面 API
└─────────────────────────────────────────┘
```

### 两种底层模式

| 模式 | 技术栈 | 适用场景 | 优势 |
|------|--------|----------|------|
| **浏览器模式** | Playwright | 抖音网页版、微博网页版、任何网页 | 精确、稳定、跨浏览器 |
| **桌面模式** | pyautogui + pywinauto | 抖音PC客户端、微信电脑版 | 支持非浏览器应用 |

### 各层职责

| 层级 | 职责 | 关键技术 |
|------|------|----------|
| 用户层 | 定义任务和规则 | YAML/JSON 配置 |
| 适配层 | 封装平台差异 | 适配器模式 |
| 执行层 | 执行原子操作 | 点击/滑动/输入 |
| 感知层 | 检测界面状态变化 | 轮询/事件监听 |
| 基础层 | 与系统交互 | Playwright / pyautogui |

---

## 核心代码

### 浏览器无障碍层（browser_layer.py）

```python
from core.browser_layer import BrowserAccessibilityLayer

# 创建 Playwright 浏览器实例
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=False)
    page = browser.new_page()
    layer = BrowserAccessibilityLayer(page)

    # 导航到抖音网页版
    layer.navigate("https://www.douyin.com")

    # 点击"登录"按钮
    layer.click_by_text("登录")

    # 滚动浏览
    layer.swipe(500, 800, 500, 200)
```

### 桌面无障碍层（desktop_layer.py）

```python
from core.desktop_layer import DesktopAccessibilityLayer

# 启动抖音桌面版
layer = DesktopAccessibilityLayer()
layer.launch_app(r"C:\Program Files\抖音\抖音.exe")

# 或连接到已运行的窗口
layer.connect_to_app("抖音")

# 点击"点赞"按钮
layer.click_by_text("点赞")

# 滑动浏览
layer.swipe(500, 800, 500, 200)
```

### 抖音网页版适配器

```python
from platforms.douyin_adapter import DouyinWebAdapter

adapter = DouyinWebAdapter(layer)
adapter.browse_feed(count=10)      # 浏览10个视频
adapter.like_current_video()       # 点赞
adapter.post_comment("好视频！")    # 发表评论
```

---

## 架构总结

```
┌──────────────────────────────────────────────────────────┐
│                     配置文件 (YAML)                       │
├──────────────────────────────────────────────────────────┤
│                                                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐   │
│  │ 抖音网页版    │  │ 抖音桌面版    │  │ 通用网页平台  │   │
│  │ DouyinWeb    │  │ DouyinDesktop│  │ WebPlatform  │   │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘   │
│         │                │                │            │
│         └────────┬───────┘────────────────┘            │
│                  ↓                                       │
│         ┌───────────────┐                                │
│         │  动作引擎      │  ← 重试、延迟、日志             │
│         └───────┬───────┘                                │
│                 ↓                                        │
│  ┌──────────────────────────┐                            │
│  │    事件监听器             │  ← 弹窗检测、验证检测      │
│  └───────────┬──────────────┘                            │
│              ↓                                           │
│  ┌──────────────────────────┐                            │
│  │ 浏览器层 / 桌面层        │  ← Playwright / pyautogui │
│  └──────────────────────────┘                            │
│                                                          │
└──────────────────────────────────────────────────────────┘
```

**核心设计原则**：
1. **分层解耦**：每层职责单一，通过接口通信
2. **适配器模式**：平台差异封装在适配器中，上层不感知
3. **开闭原则**：添加新平台无需修改已有代码
4. **双模式支持**：浏览器模式和桌面模式统一接口
5. **容错设计**：重试机制、随机延迟、操作日志

**教学价值**：
- 理解电脑端自动化的分层架构
- 学习适配器模式在自动化场景的应用
- 掌握浏览器自动化（Playwright）和桌面自动化（pyautogui）的设计
- 了解平台自动化需要处理的典型问题（弹窗、验证、延迟）
