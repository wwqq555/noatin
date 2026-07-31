# AI 初中语文作文批改系统

基于大语言模型 API 的初中语文作文智能批改工具，提供 CLI 和 GUI 两种交互方式。

## 功能

- AI 智能评分（内容/结构/语言/创意 四维度，总分 100 分）
- 自动生成优点、不足、改进建议、润色示范
- 批改历史记录管理
- 支持配置多种 API（DeepSeek / 通义千问 / 文心一言等）

## 使用方式

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 API 密钥

支持两种方式：

- **环境变量**：设置 `DEEPSEEK_API_KEY`（自动读取）
- **界面配置**：运行后进入「系统设置」填写

### 3. 运行

命令行模式：
```bash
python main.py --cli
```

GUI 模式（需 tkinter，Windows 默认支持）：
```bash
python main.py
```

## 项目结构

```
essay_grader/
├── main.py          # 程序入口
├── config.py        # 配置管理
├── grader.py        # API 调用 & 评分逻辑
├── gui.py           # tkinter 图形界面
├── storage.py       # 记录存储
├── requirements.txt
└── .gitignore
```
