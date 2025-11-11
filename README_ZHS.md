# ComfyUI-PromptsO

**版本：1.1.1**

一个为 ComfyUI 设计的综合性 AI API 集成和提示词处理工具包，提供强大的文字和图像生成功能以及进阶的提示词操作工具。

## 📝 更新日志

### 版本 1.1.1
- **错误修复**：修正了 **💀Prompts Split** 节点无法正确使用换行符分割的问题
  - 解决了选择「Newline」作为分隔符时无法按换行符分割文字的问题
  - 现在可以正确使用换行符分割文字

## 🚀 功能特色

### AI API 集成
- **💀Image with Gemini** - 使用 Google Gemini API 和您自己的 API 密钥生成图像
- **💀Image with Grok** - 使用 Grok AI API 和您自己的 API 密钥生成图像
- **💀Text with Deepseek** - 使用 Deepseek AI API 和您自己的 API 密钥生成文字
- **💀Text with Gemini** - 使用 Google Gemini API 和您自己的 API 密钥生成文字
- **💀Text with OpenAI** - 使用 OpenAI GPT API 和您自己的 API 密钥生成文字
- **💀Text with Grok** - 使用 Grok AI API 和您自己的 API 密钥生成文字

### 提示词处理工具
- **💀Prompts Combine** - 使用可自定义的分隔符合并多个提示词
- **💀Prompts Input** - 支持多行输入的进阶提示词输入
- **💀Prompts Split** - 按分隔符将提示词分割为独立输出
- **💀Prompts Replace** - 使用正则表达式或简单文字匹配替换文字模式
- **💀Prompts from Janus Pro** - 从 Janus Pro 模型中提取和处理提示词

## 📦 安装方法

### 方法 1：ComfyUI Manager（推荐）
1. 打开 ComfyUI Manager
2. 搜索「PromptsO」或「S4MUEL」
3. 点击安装
4. 重新启动 ComfyUI

### 方法 2：手动安装
1. 导航到您的 ComfyUI custom_nodes 目录：
   ```
   cd ComfyUI/custom_nodes/
   ```
2. 克隆此存储库：
   ```
   git clone https://github.com/S4MUEL-404/ComfyUI-PromptsO.git
   ```
3. 安装依赖包：
   ```
   pip install -r ComfyUI-PromptsO/requirements.txt
   ```
4. 重新启动 ComfyUI

## 🔧 依赖包

插件会自动管理其依赖包：
- **Pillow** (PIL) - 图像处理
- **NumPy** - 数值运算
- **Requests** - API 通信
- **Torch** - 深度学习运算
- **Transformers** - AI 模型处理
- **其他 AI 库** - 进阶 API 集成

## 📖 使用方法

### AI API 节点

#### 图像生成：
1. **查找节点**：所有节点在 ComfyUI 节点浏览器中都以 💀 为前缀
2. **类别**：在「💀S4PromptsO」类别下查找
3. **API 密钥**：输入您自己的 API 密钥以获得完全控制和隐私保护
4. **配置**：每个节点都提供特定参数以获得最佳结果

#### 文字生成：
1. 将任何文字生成节点添加到您的工作流程中
2. 输入您的 API 密钥和提示词
3. 配置温度、最大令牌数等参数
4. 执行工作流程以生成文字

### 提示词处理节点

#### 合并提示词：
- 使用 **💀Prompts Combine** 合并多个提示词输入
- 自定义分隔符和格式
- 适合复杂的多部分提示词

#### 分割提示词：
- 使用 **💀Prompts Split** 按分隔符分割提示词
- 适用于批处理或多输出工作流程
- 支持自定义分隔符模式

#### 文字替换：
- 使用 **💀Prompts Replace** 进行模式匹配和替换
- 支持正则表达式和简单文字匹配
- 动态提示词修改的必备工具

## 🎯 主要特色

- ✅ **多个 AI API** - 支持主要 AI 供应商，使用您自己的密钥
- ✅ **隐私保护** - 不存储数据，直接 API 通信
- ✅ **进阶提示词处理** - 全面的提示词操作工具
- ✅ **生产质量** - 企业级错误处理和日志记录
- ✅ **灵活集成** - 与现有 ComfyUI 工作流程兼容
- ✅ **成本控制** - 使用您自己的 API 密钥实现透明计费

## 📁 项目结构

```
ComfyUI-PromptsO/
├── py/                 # 核心节点实现
│   ├── imageGemini.py  # Gemini 图像生成
│   ├── imageGrok.py    # Grok 图像生成
│   ├── textDeepseek.py # Deepseek 文字生成
│   ├── textGemini.py   # Gemini 文字生成
│   ├── textOpenAI.py   # OpenAI 文字生成
│   ├── textGrok.py     # Grok 文字生成
│   ├── promptsCombine.py    # 提示词合并
│   ├── promptsInput.py      # 进阶提示词输入
│   ├── promptsSplit.py      # 提示词分割
│   ├── promptsReplace.py    # 文字替换
│   └── promptsFromJanusPro.py # Janus Pro 集成
├── cache/              # API 响应缓存
├── summary_md/         # 开发文档
├── __init__.py         # 插件初始化
├── s4_logger.py        # 日志系统
└── requirements.txt    # Python 依赖包
```

## 🤝 贡献

欢迎贡献！请随时提交 pull requests 或报告问题。

## 📜 许可证

此项目为开源项目。请遵守许可条款。

---

**作者：** S4MUEL  
**网站：** [s4muel.com](https://s4muel.com)  
**GitHub：** [https://github.com/S4MUEL-404/ComfyUI-PromptsO](https://github.com/S4MUEL-404/ComfyUI-PromptsO)
