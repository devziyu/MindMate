# MindMate - 个人全能智能体助手

基于 LangGraph + OpenAI API 的智能体团队系统，提供个人全能 AI 助手服务。

## 功能特性

- 智能体团队架构 - 多个专业化智能体协同工作
- 经济新闻分析 - 自动抓取、分析和报告生成
- 任务编排系统 - 基于 LangGraph 的状态管理和工作流
- 可扩展设计 - 轻松添加新的智能体能力

## 安装

```bash
# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env 填入你的 OPENAI_API_KEY
```

## 运行

```bash
python main.py
```

## 项目结构

```
MindMate/
├── agent/           # 智能体核心代码
│   └── graph.py     # LangGraph 工作流定义
├── nodes/           # LangGraph 节点实现
├── config/          # 配置文件和提示词
├── templates/       # HTML 模板
└── outputs/         # 生成的报告
```

## License

MIT
