#!/usr/bin/env python3
"""
ClawOS 代码审查检查清单工具
============================

自动化检查代码是否符合审查标准，生成检查报告。

用法:
    python code_review_checklist.py <file_or_directory>
    python code_review_checklist.py core/planner.py
    python code_review_checklist.py core/

Author: Code Reviewer Agent
Version: 1.0.0
"""

import sys
import os
import re
import ast
from pathlib import Path
from typing import List, Dict, Tuple
from dataclasses import dataclass, field


@dataclass
class ReviewIssue:
    """审查问题"""
    file: str
    line: int
    level: str  # 🔴 🟡 💭
    category: str
    message: str
    suggestion: str = ""


@dataclass
class ReviewReport:
    """审查报告"""
    files_checked: int = 0
    issues: List[ReviewIssue] = field(default_factory=list)
    
    def add_issue(self, issue: ReviewIssue):
        self.issues.append(issue)
    
    def summary(self) -> str:
        red = len([i for i in self.issues if i.level == "🔴"])
        yellow = len([i for i in self.issues if i.level == "🟡"])
        blue = len([i for i in self.issues if i.level == "💭"])
        return f"检查文件: {self.files_checked} | 🔴阻塞: {red} | 🟡建议: {yellow} | 💭优化: {blue}"


class PythonReviewer:
    """Python 代码审查器"""
    
    def __init__(self):
        self.report = ReviewReport()
    
    def review_file(self, filepath: str) -> List[ReviewIssue]:
        """审查单个文件"""
        issues = []
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
                lines = content.split('\n')
        except Exception as e:
            return [ReviewIssue(filepath, 0, "🔴", "读取错误", f"无法读取文件: {e}")]
        
        # 1. 基础检查
        issues.extend(self._check_basic(filepath, lines))

        # 2. 安全审查
        issues.extend(self._check_security(filepath, lines, content))

        # 3. 错误处理审查
        issues.extend(self._check_error_handling(filepath, lines, content))
        
        # 4. 可维护性审查
        issues.extend(self._check_maintainability(filepath, lines))
        
        # 5. 类型提示检查
        issues.extend(self._check_type_hints(filepath, content))
        
        # 6. Agent 特有检查（如果是相关模块）
        if 'core/' in filepath or 'agent' in filepath.lower():
            issues.extend(self._check_agent_specific(filepath, lines, content))
        
        return issues
    
    def _check_basic(self, filepath: str, lines: List[str]) -> List[ReviewIssue]:
        """基础质量检查"""
        issues = []
        
        for i, line in enumerate(lines, 1):
            # 检查过长的行
            if len(line.rstrip()) > 120:
                issues.append(ReviewIssue(
                    filepath, i, "💭", "代码风格",
                    f"行长度 {len(line)} 超过 120 字符",
                    "考虑换行或提取变量"
                ))
            
            # 检查调试代码残留
            if re.search(r'\bprint\s*\(', line) and '# debug' not in line.lower():
                # 排除 __main__ 中的 print
                if 'if __name__' not in ''.join(lines[max(0, i-5):i]):
                    issues.append(ReviewIssue(
                        filepath, i, "🟡", "调试残留",
                        "可能存在调试 print 语句",
                        "移除或使用 logging 替代"
                    ))
            
            # 检查 TODO/FIXME 注释
            if re.search(r'#\s*(TODO|FIXME|XXX)', line, re.IGNORECASE):
                issues.append(ReviewIssue(
                    filepath, i, "💭", "待办事项",
                    "存在 TODO/FIXME 注释",
                    "考虑创建 issue 跟踪或立即处理"
                ))
        
        return issues
    
    def _check_security(self, filepath: str, lines: List[str], content: str) -> List[ReviewIssue]:
        """安全检查"""
        issues = []
        
        for i, line in enumerate(lines, 1):
            # 检查 os.system 使用
            if re.search(r'os\.system\s*\(', line):
                issues.append(ReviewIssue(
                    filepath, i, "🔴", "安全风险",
                    "使用 os.system 可能存在命令注入风险",
                    "使用 subprocess.run 替代，并验证输入"
                ))
            
            # 检查 eval/exec
            if re.search(r'\b(eval|exec)\s*\(', line):
                issues.append(ReviewIssue(
                    filepath, i, "🔴", "安全风险",
                    "使用 eval/exec 可能导致代码注入",
                    "避免使用，或确保输入完全可信"
                ))
            
            # 检查 pickle 使用
            if re.search(r'import\s+pickle|from\s+pickle', line):
                issues.append(ReviewIssue(
                    filepath, i, "🔴", "安全风险",
                    "pickle 反序列化可能导致代码执行",
                    "考虑使用 json 或其他安全序列化方式"
                ))
            
            # 检查硬编码密钥（简单模式）
            if re.search(r'(password|secret|key|token)\s*=\s*["\'][^"\']+["\']', line, re.IGNORECASE):
                issues.append(ReviewIssue(
                    filepath, i, "🔴", "敏感信息",
                    "可能硬编码了敏感信息",
                    "使用环境变量或配置文件，不要提交到代码库"
                ))
            
            # 检查路径拼接（潜在路径遍历）
            if re.search(r'[\'"]\s*\+\s*.*input|user.*filepath', line, re.IGNORECASE):
                issues.append(ReviewIssue(
                    filepath, i, "🟡", "路径安全",
                    "用户输入直接用于路径拼接",
                    "使用 os.path.join 并验证路径在允许范围内"
                ))
        
        return issues
    
    def _check_error_handling(self, filepath: str, lines: List[str], content: str) -> List[ReviewIssue]:
        """错误处理检查"""
        issues = []
        
        # 尝试解析 AST
        try:
            tree = ast.parse(content)
        except SyntaxError:
            return issues
        
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                # 检查函数是否有文档字符串
                if not ast.get_docstring(node):
                    issues.append(ReviewIssue(
                        filepath, node.lineno, "🟡", "文档缺失",
                        f"函数 '{node.name}' 缺少 docstring",
                        "添加简要说明函数功能、参数和返回值的文档字符串"
                    ))
                
                # 检查是否有异常处理（对于可能出错的操作）
                has_try = any(isinstance(n, ast.Try) for n in ast.walk(node))
                # 简单启发：如果函数名暗示可能有IO操作
                if any(kw in node.name.lower() for kw in ['read', 'write', 'fetch', 'request', 'execute']):
                    if not has_try:
                        issues.append(ReviewIssue(
                            filepath, node.lineno, "🟡", "错误处理",
                            f"函数 '{node.name}' 可能执行IO操作但无异常捕获",
                            "考虑添加 try-except 处理可能的异常"
                        ))
        
        return issues
    
    def _check_maintainability(self, filepath: str, lines: List[str]) -> List[ReviewIssue]:
        """可维护性检查"""
        issues = []
        
        # 检查过长的函数（简单按行数）
        in_function = False
        func_name = ""
        func_start = 0
        func_lines = 0
        
        for i, line in enumerate(lines, 1):
            if re.match(r'^\s*def\s+\w+', line):
                if in_function and func_lines > 50:
                    issues.append(ReviewIssue(
                        filepath, func_start, "🟡", "函数过长",
                        f"函数 '{func_name}' 有 {func_lines} 行，建议不超过 50 行",
                        "考虑拆分为多个小函数"
                    ))
                in_function = True
                func_name = re.search(r'def\s+(\w+)', line).group(1)
                func_start = i
                func_lines = 0
            elif in_function:
                func_lines += 1
        
        # 检查最后的未处理函数
        if in_function and func_lines > 50:
            issues.append(ReviewIssue(
                filepath, func_start, "🟡", "函数过长",
                f"函数 '{func_name}' 有 {func_lines} 行",
                "考虑拆分"
            ))
        
        # 检查魔法数字
        for i, line in enumerate(lines, 1):
            # 跳过注释和字符串
            if line.strip().startswith('#'):
                continue
            # 查找独立的数字（排除简单的 0, 1, -1, 2 等）
            numbers = re.findall(r'\b(\d{2,})\b', line)
            for num in numbers:
                if int(num) > 10:  # 两位数以上可能是魔法数字
                    issues.append(ReviewIssue(
                        filepath, i, "💭", "魔法数字",
                        f"发现数字字面量: {num}",
                        "考虑使用命名常量替代"
                    ))
        
        return issues
    
    def _check_type_hints(self, filepath: str, content: str) -> List[ReviewIssue]:
        """类型提示检查"""
        issues = []
        
        try:
            tree = ast.parse(content)
        except SyntaxError:
            return issues
        
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                # 检查是否有返回类型注解
                if node.returns is None:
                    # 排除 __init__ 和一些特殊方法
                    if node.name not in ['__init__', '__str__', '__repr__', '__call__']:
                        issues.append(ReviewIssue(
                            filepath, node.lineno, "💭", "类型提示",
                            f"函数 '{node.name}' 缺少返回类型注解",
                            "添加 -> ReturnType 注解"
                        ))
                
                # 检查参数类型注解（忽略 self 和 cls）
                for arg in node.args.args:
                    # 跳过 self 和 cls（Python 惯例）
                    if arg.arg in ('self', 'cls'):
                        continue
                    if arg.annotation is None:
                        issues.append(ReviewIssue(
                            filepath, node.lineno, "💭", "类型提示",
                            f"参数 '{arg.arg}' 缺少类型注解",
                            "添加类型提示提高可读性"
                        ))
        
        return issues
    
    def _check_agent_specific(self, filepath: str, lines: List[str], content: str) -> List[ReviewIssue]:
        """Agent 系统特有检查"""
        issues = []
        
        for i, line in enumerate(lines, 1):
            # 检查是否有无限循环风险
            if re.search(r'while\s+True', line):
                # 检查是否有明确的 break
                context = ''.join(lines[max(0, i-5):i+10])
                if 'break' not in context:
                    issues.append(ReviewIssue(
                        filepath, i, "🟡", "循环安全",
                        "while True 循环未发现明确的退出条件",
                        "确保有 break 或超时机制"
                    ))
            
            # 检查是否有可能长时间运行的操作（无超时）
            if re.search(r'(requests\.|urllib|subprocess)', line):
                if 'timeout' not in line and 'timeout' not in ''.join(lines[max(0, i-3):i+3]):
                    issues.append(ReviewIssue(
                        filepath, i, "🟡", "超时保护",
                        "可能有耗时的外部调用但无超时设置",
                        "添加 timeout 参数"
                    ))
        
        return issues
    
    def review_path(self, path: str) -> ReviewReport:
        """审查路径（文件或目录）"""
        path_obj = Path(path)
        
        if path_obj.is_file() and path_obj.suffix == '.py':
            self.report.files_checked += 1
            issues = self.review_file(path)
            for issue in issues:
                self.report.add_issue(issue)
        
        elif path_obj.is_dir():
            for py_file in path_obj.rglob('*.py'):
                # 跳过测试文件和缓存
                if '__pycache__' in str(py_file) or 'test_' in py_file.name:
                    continue
                self.report.files_checked += 1
                issues = self.review_file(str(py_file))
                for issue in issues:
                    self.report.add_issue(issue)
        
        return self.report


def print_report(report: ReviewReport):
    """打印审查报告"""
    print("\n" + "=" * 70)
    print("ClawOS 代码审查报告")
    print("=" * 70)
    print(f"\n{report.summary()}\n")
    
    if not report.issues:
        print("✅ 未发现明显问题！")
        return
    
    # 按优先级分组
    by_level = {}
    for issue in report.issues:
        by_level.setdefault(issue.level, []).append(issue)
    
    # 打印 🔴 阻塞性问题
    if '🔴' in by_level:
        print("\n🔴 阻塞性问题（必须修复）")
        print("-" * 70)
        for issue in by_level['🔴']:
            print(f"\n[{issue.file}:{issue.line}] {issue.category}")
            print(f"  {issue.message}")
            if issue.suggestion:
                print(f"  💡 建议: {issue.suggestion}")
    
    # 打印 🟡 建议性问题
    if '🟡' in by_level:
        print("\n\n🟡 建议改进（强烈建议修复）")
        print("-" * 70)
        for issue in by_level['🟡']:
            print(f"\n[{issue.file}:{issue.line}] {issue.category}")
            print(f"  {issue.message}")
            if issue.suggestion:
                print(f"  💡 建议: {issue.suggestion}")
    
    # 打印 💭 优化建议
    if '💭' in by_level:
        print("\n\n💭 优化建议（可选改进）")
        print("-" * 70)
        for issue in by_level['💭'][:10]:  # 只显示前10个
            print(f"\n[{issue.file}:{issue.line}] {issue.category}")
            print(f"  {issue.message}")
            if issue.suggestion:
                print(f"  💡 建议: {issue.suggestion}")
        
        if len(by_level['💭']) > 10:
            print(f"\n... 还有 {len(by_level['💭']) - 10} 条优化建议（省略）")
    
    print("\n" + "=" * 70)
    print("审查完成。请根据优先级修复问题后重新审查。")
    print("=" * 70 + "\n")


def main():
    if len(sys.argv) < 2:
        print("用法: python code_review_checklist.py <文件或目录>")
        print("示例: python code_review_checklist.py core/planner.py")
        print("      python code_review_checklist.py core/")
        sys.exit(1)
    
    target = sys.argv[1]
    
    if not os.path.exists(target):
        print(f"错误: 路径不存在: {target}")
        sys.exit(1)
    
    print(f"开始审查: {target}")
    
    reviewer = PythonReviewer()
    report = reviewer.review_path(target)
    
    print_report(report)
    
    # 返回退出码（有问题返回1，没问题返回0）
    red_issues = len([i for i in report.issues if i.level == "🔴"])
    sys.exit(1 if red_issues > 0 else 0)


if __name__ == "__main__":
    main()
