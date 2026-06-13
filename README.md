# AI 产品情报站

一个用 Python + Streamlit 构建的 AI 产品动态追踪工具。它面向 AI 行业的产品经理、创业者和长期关注者，帮助用户把过去 7 天的主要产品动作压缩成一份高信息密度的中文情报简报。

## 项目动机

我自己需要持续追踪 AI 产品动态，但现在没有一个足够顺手的工具：社交媒体太碎，新闻列表太泛，官方博客又分散在不同公司的网站里。这个项目希望把「发生了什么」和「这意味着什么」放在一起，减少每天刷信息流的成本。

## 目标用户

- AI 产品经理：需要快速理解主要竞品的产品动作和战略信号。
- AI 创业者：需要观察头部公司的方向变化，寻找机会窗口。
- 行业研究者和关注者：希望定期获得结构化、可复制的 AI 产品情报。

## 功能说明

- 默认追踪 OpenAI、Anthropic、Google DeepMind、Figma、Notion AI、Perplexity。
- 支持在侧边栏添加其他公司。
- 支持在侧边栏输入 OpenAI API Key，也支持从 `.env` 读取。
- 支持一键测试 API 连接，用低成本短请求确认 API Key 和模型是否可用。
- 点击「生成今日情报」后，调用 OpenAI Responses API 并开启 web search。
- 自动搜索过去 7 天的产品更新、官方博客、发布说明和重要动态。
- 每条动态输出三层分析：
  - 发生了什么：一句话事实描述
  - 为什么现在做：战略意图推测
  - 对竞品意味着什么：竞争信号解读
- 每家公司以深色卡片展示动态，附来源、日期和置信度。
- 自动生成「本周 AI 产品情报简报」，支持一键复制和 Markdown 下载。

## 本地运行步骤

1. 克隆或下载项目后进入项目目录。

2. 创建并激活虚拟环境。

```bash
python3 -m venv .venv
source .venv/bin/activate
```

3. 安装依赖。

```bash
pip install -r requirements.txt
```

4. 配置 API Key。

方式一：复制 `.env.example` 为 `.env`，填入你的 OpenAI API Key。

```bash
cp .env.example .env
```

```env
OPENAI_API_KEY=sk-your-api-key
OPENAI_MODEL=gpt-4.1
OPENAI_BASE_URL=https://api.openai.com/v1
```

方式二：启动应用后，直接在侧边栏的密码输入框中粘贴 API Key。

如果你使用的是 OpenAI API 中转或代理服务，请把侧边栏里的 `Base URL` 改成服务商提供的 `/v1` 地址；官方 OpenAI Key 保持默认 `https://api.openai.com/v1` 即可。

5. 启动 Streamlit。

```bash
streamlit run app.py
```

打开终端提示的本地地址，一般是 `http://localhost:8501`。

## 项目结构

```text
.
├── app.py                 # Streamlit 界面
├── intelligence.py        # 情报生成、JSON 解析、Markdown 格式化
├── requirements.txt       # Python 依赖
├── .env.example           # 环境变量示例
├── .gitignore             # Git 忽略规则
└── tests/
    └── test_intelligence.py
```

## 运行测试

项目内置了不依赖 API Key 的基础测试，用来检查 JSON 解析、公司排序和 Markdown 简报格式。

```bash
python -m unittest tests/test_intelligence.py
```

## 已知局限

- 情报质量依赖 OpenAI web search 的检索结果和模型判断。
- 「为什么现在做」和「对竞品意味着什么」属于分析推测，不应当被当作确定事实。
- 某些公司一周内可能没有可靠公开动态，应用会显示暂无高置信动态。
- 不同模型对 web search 和结构化 JSON 的稳定性可能不同；如果默认模型不可用，可以在侧边栏或 `.env` 中修改 `OPENAI_MODEL`。
- 当前版本没有持久化历史简报，也没有自动定时任务。

## 下一步计划

- 增加历史简报存档，支持按日期回看。
- 支持按产品线分类，例如模型、Agent、搜索、设计工具、办公协作。
- 增加来源可信度评分和重复新闻去重。
- 支持导出为 Notion/飞书适合粘贴的格式。
- 增加定时生成和邮件/飞书机器人推送。
- 增加 GitHub Actions 示例，方便部署到 Streamlit Community Cloud。

## 安全说明

项目不会硬编码 API Key，也不会把 `.env` 提交到仓库。侧边栏输入的 API Key 只在当前会话中使用。
