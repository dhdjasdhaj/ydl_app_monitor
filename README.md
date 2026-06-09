# 壹点灵 App 端监控与 AI 回复控制台

这个项目使用安卓真机 + Appium 控制壹点灵 App 的真实界面，完成：

- 低频轮询目标板块的新帖子
- 识别抑郁相关内容和高风险内容
- 调用 OpenAI-compatible LLM 生成回复
- 通过 Streamlit 控制干运行、真实发布、限频和急停
- 保存帖子、回复、互动和运行统计到 CSV

项目不使用 Fiddler、Frida、Magisk、APK 逆向、证书绕过或隐藏接口复用。所有发布动作都通过 App 的真实 UI 完成。

## 安装

```powershell
cd C:\Users\stc_0\ydl_app_monitor
python -m pip install -r requirements.txt
npm install -g appium
appium driver install uiautomator2
```

安装 Android SDK Platform Tools 后，确认手机可见：

```powershell
adb devices -l
```

启动 Appium：

```powershell
.\start_appium.ps1
```

## 配置

复制配置：

```powershell
Copy-Item .env.example .env
```

先保持：

```env
DRY_RUN=true
ENABLE_REAL_POST=false
```

设置 `LLM_API_KEY` 后再运行。

如果你确认要真实发布，必须同时设置：

```env
DRY_RUN=false
ENABLE_REAL_POST=true
REAL_POST_CONFIRMATION=I_UNDERSTAND_REAL_POSTING
```

高风险内容会被拦截，不会自动发布。

## 运行

```powershell
.\start_dashboard.ps1
```

或者先做一次 UI 校准：

```powershell
python calibrate.py
```

校准会保存当前 App 的页面 XML 和截图到 `data/dumps`。如果定位不到评论框或发送按钮，调整 `.env` 中：

- `TARGET_TAB_TEXTS`
- `COMMENT_ENTRY_TEXTS`
- `COMMENT_INPUT_HINTS`
- `SEND_BUTTON_TEXTS`

## 安全边界

默认不会真实发布。真实发布开启后也会受这些限制：

- 每小时最大发布数
- 两次发布最小间隔
- 高风险内容拦截
- 登录失效/验证码/频繁操作提示时自动暂停
- Streamlit 急停
