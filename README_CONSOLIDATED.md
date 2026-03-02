# MindMate 精简智能体系统

## 项目概述

将原有的100+个智能体精简为**30个核心智能体**，每个智能体功能更强大、更集中。

## 精简对比

| 指标 | 原版 | 精简版 | 减少 |
|------|------|--------|------|
| 智能体数量 | 100 | 30 | 70% |
| 类别数量 | 16 | 16 | - |
| 代码维护 | 复杂 | 简洁 | ✅ |

## 30个核心智能体

### 1. 代码开发类 (2个)
| 智能体 | 合并的原智能体 | 功能 |
|--------|---------------|------|
| **code_master** | code_analyzer, code_refactor, code_formatter, dependency_checker, code_searcher | 代码分析、重构、格式化、依赖检查、语义搜索 |
| **doc_generator** | doc_generator | API文档、注释、README生成 |

### 2. 文件管理类 (2个)
| 智能体 | 合并的原智能体 | 功能 |
|--------|---------------|------|
| **file_manager** | file_organizer, duplicate_finder, backup_manager, file_cleaner, archive_manager | 整理、去重、备份、清理、归档 |
| **file_converter** | batch_rename, file_converter | 重命名、格式转换 |

### 3. 数据处理类 (2个)
| 智能体 | 合并的原智能体 | 功能 |
|--------|---------------|------|
| **data_processor** | csv_processor, excel_processor, json_validator, data_cleaner, data_transformer, data_merger | CSV/Excel/JSON处理、清洗、转换、合并 |
| **data_validator** | data_validator, data_anonymizer | 数据验证、脱敏 |

### 4. 文档处理类 (2个)
| 智能体 | 合并的原智能体 | 功能 |
|--------|---------------|------|
| **pdf_tools** | pdf_merger, pdf_splitter, pdf_extractor | PDF合并、分割、提取 |
| **doc_converter** | word_processor, markdown_converter | Word转换、Markdown互转 |

### 5. Web自动化类 (1个)
| 智能体 | 合并的原智能体 | 功能 |
|--------|---------------|------|
| **web_assistant** | web_scraper, api_client, link_checker, rss_reader, page_monitor | 网页抓取、API调用、链接检查、RSS、页面监控 |

### 6. 系统管理类 (3个)
| 智能体 | 合并的原智能体 | 功能 |
|--------|---------------|------|
| **system_monitor** | process_monitor, resource_monitor, performance_profiler | 进程监控、资源监控、性能分析 |
| **log_analyzer** | log_analyzer | 日志解析、错误检测、统计分析 |
| **task_scheduler** | scheduler, service_manager | 定时任务、服务管理 |

### 7. 通信类 (1个)
| 智能体 | 合并的原智能体 | 功能 |
|--------|---------------|------|
| **notification_center** | email_sender, email_reader, notification_sender, webhook_sender, alert_manager | 邮件、通知、Webhook、告警 |

### 8. 图像处理类 (1个)
| 智能体 | 合并的原智能体 | 功能 |
|--------|---------------|------|
| **image_editor** | image_resizer, image_converter, image_compressor, watermark_adder, thumbnail_generator | 缩放、转换、压缩、水印、缩略图 |

### 9. 版本控制类 (2个)
| 智能体 | 合并的原智能体 | 功能 |
|--------|---------------|------|
| **git_helper** | git_commiter, branch_manager, conflict_resolver, changelog_generator | Git提交、分支管理、冲突解决、变更日志 |
| **release_manager** | release_manager | 版本管理、标签、发布、回滚 |

### 10. 测试类 (3个)
| 智能体 | 合并的原智能体 | 功能 |
|--------|---------------|------|
| **test_runner** | unit_test_runner, integration_tester, api_tester, coverage_reporter | 单元测试、集成测试、API测试、覆盖率 |
| **e2e_tester** | e2e_tester, ui_tester | E2E测试、UI测试 |
| **load_tester** | load_tester | 负载测试、压力测试 |

### 11. AI/ML类 (2个)
| 智能体 | 合并的原智能体 | 功能 |
|--------|---------------|------|
| **ml_assistant** | ml_data_preparer, model_trainer, model_evaluator | 数据准备、模型训练、评估 |
| **ai_studio** | prompt_optimizer, embedding_generator, rag_builder | 提示词优化、向量生成、RAG |

### 12. 安全类 (2个)
| 智能体 | 合并的原智能体 | 功能 |
|--------|---------------|------|
| **security_scanner** | secret_scanner, vulnerability_scanner, input_validator | 密钥扫描、漏洞扫描、输入验证 |
| **audit_logger** | audit_logger, permission_checker | 审计日志、权限检查 |

### 13. DevOps类 (2个)
| 智能体 | 合并的原智能体 | 功能 |
|--------|---------------|------|
| **deploy_manager** | deploy_agent, docker_manager, rollback_agent, health_checker | 部署、Docker、健康检查、回滚 |
| **ci_builder** | ci_config_generator | CI/CD配置生成 |

### 14. 项目管理类 (2个)
| 智能体 | 合并的原智能体 | 功能 |
|--------|---------------|------|
| **project_tracker** | task_tracker, time_tracker, goal_tracker | 任务管理、时间追踪、目标追踪 |
| **doc_assistant** | report_generator, note_organizer, meeting_scheduler | 报告生成、笔记整理、会议调度 |

### 15. 文本处理类 (2个)
| 智能体 | 合并的原智能体 | 功能 |
|--------|---------------|------|
| **text_analyzer** | text_summarizer, keyword_extractor, sentiment_analyzer, text_classifier | 摘要、关键词、情感分析、分类 |
| **translator** | translator, plagiarism_checker, readability_scorer | 翻译、查重、可读性评分 |

### 16. 数据库类 (2个)
| 智能体 | 合并的原智能体 | 功能 |
|--------|---------------|------|
| **db_manager** | query_optimizer, migration_manager, backup_restorer | 查询优化、迁移管理、备份恢复 |
| **data_seeder** | data_seed, schema_comparator | 测试数据生成、结构比较 |

## 使用方法

```bash
# 列出所有智能体
python main.py --list

# 查看系统资源
python main.py --agent system_monitor --operation resources

# 整理文件
python main.py --agent file_manager --operation organize --target ./downloads

# 代码分析
python main.py --agent code_master --operation analyze --target ./src

# Git提交
python main.py --agent git_helper --operation commit --target .

# 运行测试
python main.py --agent test_runner --operation unit --target ./tests
```

## 技术架构

- **继承BaseAgent** - 统一的智能体基类
- **LangGraph工作流** - 状态图管理
- **operation参数** - 一智能体多功能
- **异步实现** - 高性能并发处理

## 文档

- 需求文档: `docs/requirements/requirement-agents-consolidated.json`
- 测试脚本: `test_consolidated_agents.py`
