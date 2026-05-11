# ClawOS 代码审查快速入门

> 5分钟上手代码审查流程

---

## 🚀 快速开始

### 1️⃣ 安装审查工具依赖

```bash
pip install flake8 mypy pylint bandit pytest pytest-cov
```

或使用项目 requirements.txt：
```bash
pip install -r requirements.txt
echo "flake8>=6.0" >> requirements.txt
echo "mypy>=1.0" >> requirements.txt
echo "bandit>=1.7" >> requirements.txt
```

---

### 2️⃣ 提交代码前自审

```bash
# 1. 运行自动化审查工具
python scripts/code_review_checklist.py core/planner.py

# 2. 运行代码风格检查
flake8 core/ --max-line-length=120

# 3. 运行类型检查（可选）
mypy core/ --ignore-missing-imports

# 4. 运行测试
pytest scripts/test_*.py -v

# 5. 检查测试覆盖率
pytest --cov=core --cov-report=term
```

---

### 3️⃣ 创建 Pull Request

1. 使用 `docs/PR_DESCRIPTION_TEMPLATE.md` 模板填写 PR 描述
2. 确保完成自查清单中的所有项
3. 提交 PR，等待审查

---

### 4️⃣ 审查别人代码

1. 阅读 `docs/CODE_REVIEW_STANDARDS.md` 了解标准
2. 使用 `docs/REVIEW_COMMENT_TEMPLATE.md` 模板给出反馈
3. 参考 `docs/EXAMPLE_REVIEW.md` 查看示例

**快速审查命令**：
```bash
# 审查单个文件
python scripts/code_review_checklist.py path/to/file.py

# 审查整个目录
python scripts/code_review_checklist.py core/

# 审查时重点关注 🔴 问题
python scripts/code_review_checklist.py core/ | grep "🔴"
```

---

## 📋 审查优先级速查

| 标记 | 含义 | 必须修复？ | 示例 |
|------|------|-----------|------|
| 🔴 | 阻塞性问题 | ✅ 是 | 安全漏洞、数据丢失风险 |
| 🟡 | 建议改进 | ⚠️ 强烈建议 | 缺少测试、函数过长 |
| 💭 | 优化建议 | ❌ 可选 | 代码风格、文档改进 |

**原则**：没有 🔴 问题才能合并！

---

## 🛠️ 工具速查表

### 自动化工具

| 工具 | 用途 | 命令 |
|------|------|------|
| `code_review_checklist.py` | 自定义审查 | `python scripts/code_review_checklist.py <path>` |
| flake8 | 代码风格 | `flake8 core/ --max-line-length=120` |
| mypy | 类型检查 | `mypy core/` |
| bandit | 安全扫描 | `bandit -r core/` |
| pytest | 测试 | `pytest --cov=core` |

### 审查模板

| 模板 | 用途 | 路径 |
|------|------|------|
| PR 描述模板 | 提交 PR 时填写 | `docs/PR_DESCRIPTION_TEMPLATE.md` |
| 审查意见模板 | 给出审查反馈 | `docs/REVIEW_COMMENT_TEMPLATE.md` |
| 审查标准 | 完整审查规范 | `docs/CODE_REVIEW_STANDARDS.md` |
| 审查示例 | 学习如何审查 | `docs/EXAMPLE_REVIEW.md` |

---

## 💡 审查最佳实践

### 开发者（提交代码）
- ✅ 提交前先自审，不要依赖审查者发现问题
- ✅ 一个 PR 只做一件事，保持变更范围小
- ✅ Commit message 清晰，说明"为什么"而不只是"改了什么"
- ✅ 添加测试，特别是边界条件和错误路径
- ✅ 回应审查意见时，说明如何修复或为什么不改

### 审查者（审查代码）
- ✅ 24小时内开始审查，尊重别人的时间
- ✅ 先理解变更目的，再评价实现
- ✅ 批评代码，不批评人
- ✅ 解释"为什么"，不只是"怎么改"
- ✅ 表扬好的实现，不只是挑错
- ✅ 给出具体建议，不要说"这段代码有问题"

---

## ⚡ 常见问题

### Q: 审查需要多长时间？
A: 每个 PR 建议控制在 30 分钟内。超过时间说明 PR 太大，应该拆分。

### Q: 如何处理审查意见？
A: 
1. 🔴 问题必须修复
2. 🟡 问题建议修复，如若不修复需说明理由
3. 💭 问题可选，有时间再改进

### Q: 自动化工具报告很多 💭 问题，都要修吗？
A: 不需要。💭 是优化建议，优先修复 🔴 和 🟡。可以根据项目阶段选择性修复。

### Q: 紧急修复（Hotfix）需要审查吗？
A: 需要，但可以简化流程：
1. 至少 1 人快速审查（15分钟内）
2. 事后补充完整审查记录
3. 24小时内补充测试

### Q: 新人 PR 应该怎么审查？
A: 多给指导和解释，不要只说"改这里"。说明"为什么这样改更好"，推荐学习资源。

---

## 📞 获取帮助

- **审查标准问题**: 阅读 `docs/CODE_REVIEW_STANDARDS.md`
- **工具使用问题**: 运行 `python scripts/code_review_checklist.py --help`
- **审查意见模板**: 查看 `docs/REVIEW_COMMENT_TEMPLATE.md`
- **示例参考**: 查看 `docs/EXAMPLE_REVIEW.md`

---

**下一步**: 
1. 安装工具依赖
2. 运行 `python scripts/code_review_checklist.py core/` 试一试
3. 阅读完整标准 `docs/CODE_REVIEW_STANDARDS.md`

**Happy Reviewing! 🎉**
