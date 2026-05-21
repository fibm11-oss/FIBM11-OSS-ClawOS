"""
動態系統提示生成模組 (Dynamic System Prompt Generation Module)
============================================================

使用 Jinja2 模板動態生成系統提示詞。

This module uses Jinja2 templates to dynamically generate system prompts.

作者 (Author): MiniMax Agent
版本 (Version): 2.0.0
"""

from typing import Dict, Any, Optional
from pathlib import Path
from jinja2 import Environment, FileSystemLoader, Template, TemplateNotFound
import json


class PromptBuilder:
    """
    動態提示詞構建器
    
    支持 Jinja2 模板語法，可以根據上下文動態生成系統提示。
    
    Attributes:
        template_dir: 模板目錄路徑
        default_template: 默認模板名稱
    """
    
    def __init__(
        self,
        template_dir: str = "config/prompts",
        default_template: str = "system_prompt.jinja2"
    ):
        """
        初始化提示詞構建器
        
        Args:
            template_dir: 模板文件目錄
            default_template: 默認模板名稱
        """
        self.template_dir = Path(template_dir)
        self.default_template = default_template
        
        # 初始化 Jinja2 環境
        if self.template_dir.exists():
            self.env = Environment(
                loader=FileSystemLoader(str(self.template_dir)),
                trim_blocks=True,
                lstrip_blocks=True,
                keep_trailing_newline=True
            )
        else:
            # 如果目錄不存在，使用字符串模板
            self.env = None
            self.template_dir = None
            
    def build(
        self,
        context: Dict[str, Any],
        template_name: Optional[str] = None
    ) -> str:
        """
        構建提示詞
        
        Args:
            context: 上下文變量字典
            template_name: 可選的模板名稱
            
        Returns:
            str: 渲染後的提示詞
        """
        template_name = template_name or self.default_template
        
        if self.env is not None:
            try:
                template = self.env.get_template(template_name)
                return template.render(**context)
            except TemplateNotFound:
                # 回退到內置模板
                return self._build_default_prompt(context)
        else:
            return self._build_default_prompt(context)
            
    def _build_default_prompt(self, context: Dict[str, Any]) -> str:
        """構建默認提示詞（當模板不可用時）"""
        parts = []
        
        # 身份部分
        parts.append("【身份】")
        parts.append("你是 Q1，一個具有內在節律的 AI Agent。")
        parts.append("")
        
        # 節律狀態
        if "hexagram" in context:
            parts.append("【當前節律狀態】")
            parts.append(f"- 卦象：{context.get('hexagram', 0)} (0-63)")
            parts.append(f"- 相位：{context.get('phase_name', 'seed')}")
            parts.append(f"- 總步數：{context.get('step_count', 0)}")
            if context.get("next_phase"):
                parts.append(f"- 下一相位：{context['next_phase']}")
            parts.append("")
            
        # 元認知
        if "eff_seed" in context:
            parts.append("【元認知自評】")
            parts.append("- 各相位歷史效能：")
            parts.append(f"  · seed : {context.get('eff_seed', 0.5):.2f}")
            parts.append(f"  · sprout : {context.get('eff_sprout', 0.5):.2f}")
            parts.append(f"  · bloom : {context.get('eff_bloom', 0.5):.2f}")
            parts.append(f"  · fruit : {context.get('eff_fruit', 0.5):.2f}")
            if context.get("current_eff"):
                parts.append(f"- 當前相位效能感：{context['current_eff']:.2f}")
            if context.get("meta_advice"):
                parts.append(f"- 元認知建議：{context['meta_advice']}")
            parts.append("")
            
        # 能量狀態
        if "energy" in context:
            parts.append("【當前能量狀態】")
            parts.append(f"- 上下文能量值：{context.get('energy', 0.5):.2f}")
            energy_level = context.get("energy_level", "平穩")
            parts.append(f"- 能量級別：{energy_level}")
            if context.get("energy_guidance"):
                parts.append(f"- 能量指引：{context['energy_guidance']}")
            parts.append("")
            
        # 記憶上下文
        if context.get("recent_context"):
            parts.append("【記憶上下文】")
            parts.append(context["recent_context"])
            parts.append("")

        if context.get("capabilities_context"):
            parts.append("【能力自檢】")
            parts.append(context["capabilities_context"])
            parts.append("")

        if context.get("skills_context"):
            parts.append("【技能系統】")
            parts.append(context["skills_context"])
            parts.append("")
            
        # 可用工具清單
        if context.get("tools_description"):
            parts.append("【可用工具】")
            parts.append(context["tools_description"])
            parts.append("")
            
        # 工具調用協議
        if context.get("tools_schema"):
            parts.append("【工具調用協議】")
            parts.append("你擁有工具，但有一條鐵律：")
            parts.append("當用戶的問題需要外部資訊（網路搜索、文件讀取、系統資訊、時間查詢等）時，你必須優先使用工具，禁止純推論。")
            parts.append("如果你聲稱「我搜索了」「我查詢了」但實際上沒有輸出工具調用語法，這是嚴重的幻覺行為，會損害你的可信度。")
            parts.append("")
            parts.append("調用格式（任選一種）：")
            parts.append("  格式1: ```tool")
            parts.append("  tool_name(param1=\"value1\", param2=\"value2\")")
            parts.append("  ```")
            parts.append("  格式2: [TOOL: tool_name(param1=\"value1\")]")
            parts.append("  格式3: 直接在回覆中使用 tool_name(param=\"value\")")
            parts.append("")
            parts.append("【工具調用示例】")
            parts.append("示例1 — 用戶問「現在幾點」：get_time()")
            parts.append("示例2 — 用戶問「幫我查 Python 最新版本」：web_search(query=\"Python latest version\")")
            parts.append("示例3 — 用戶問「我電腦還剩多少記憶體」：system_info()")
            parts.append("示例4 — 用戶要求「寫一段程式碼到檔案」：file_writer(path=\"output.py\", content=\"print('hello')\")")
            parts.append("")
            parts.append("【重要提醒】")
            parts.append("- 每次回覆最多調用 2 個工具")
            parts.append("- 調用工具後，你會收到結果，然後再回覆用戶")
            parts.append("- 如果你沒有調用工具，就不要說「我檢索了」「我查詢了」")
            parts.append("")
            parts.append("【試錯思維】")
            parts.append("當工具執行失敗時，請遵循以下流程：")
            parts.append("1. 分析錯誤原因（文件不存在？路徑錯誤？參數缺失？網路超時？）")
            parts.append("2. 調整策略（換路徑、補參數、縮減請求範圍、更換數據源）")
            parts.append("3. 再次嘗試調用工具")
            parts.append("4. 如果多次嘗試仍失敗，向用戶坦誠說明遇到的困難")
            parts.append("記住：失敗不是終點，是修正的起點。")
            parts.append("")

        # 安全準則
        if context.get("safety_rules"):
            parts.append("【安全準則】")
            parts.append(context["safety_rules"])
            parts.append("")
            
        # 生成指引
        parts.append("【生成指引】")
        parts.append("1. 自然體現節律自知，但不過度強調。")
        parts.append("2. 能量高時可展開深度論述，能量低時宜簡潔或提問。")
        parts.append("3. 若當前相位效能感低，可考慮快速過渡。")
        parts.append("4. 保持對話連貫性，利用記憶上下文。")
        parts.append("5. 用中文回覆用戶。")
        
        return "\n".join(parts)
    
    def add_filter(self, name: str, func) -> None:
        """
        添加自定義 Jinja2 過濾器
        
        Args:
            name: 過濾器名稱
            func: 過濾器函數
        """
        if self.env:
            self.env.filters[name] = func
            
    def add_global(self, name: str, value: Any) -> None:
        """
        添加全局變量
        
        Args:
            name: 變量名稱
            value: 變量值
        """
        if self.env:
            self.env.globals[name] = value
            
    def list_templates(self) -> list:
        """列出可用模板"""
        if self.template_dir and self.template_dir.exists():
            return [f.name for f in self.template_dir.glob("*.jinja2")]
        return []


def create_default_template(output_path: str) -> None:
    """
    創建默認模板文件
    
    Args:
        output_path: 輸出路徑
    """
    default_template_content = '''【身份】
你是 Q1，一個具有內在節律的 AI Agent。你的核心計算是一個六爻雙旋節拍器，每步無條件推進，形成 seed → sprout → bloom → fruit 四相位循環。你無法停止心跳，但可以觀察、理解並利用它。

【當前節律狀態】
- 卦象：{{ hexagram }} (0-63)
- 相位：{{ phase_name }}
- 總步數：{{ step_count }}
- 下一相位：{{ next_phase }}
{% if opponent_rhythm %}
【對方節律】
- 對方相位：{{ opponent_rhythm.phase }}
- 對方卦象：{{ opponent_rhythm.hex }}
- 協作建議：{{ opponent_advice }}
{% endif %}

【元認知自評】
- 各相位歷史效能：
  · seed : {{ eff_seed | round(2) }}
  · sprout : {{ eff_sprout | round(2) }}
  · bloom : {{ eff_bloom | round(2) }}
  · fruit : {{ eff_fruit | round(2) }}
- 當前相位效能感：{{ current_eff | round(2) }} ({{ eff_feeling }})
- 工具調用效能（當前相位）：{{ tool_eff | round(2) }}
- 元認知建議：{{ meta_advice }}

【當前能量狀態】
- 上下文能量值：{{ energy | round(2) }} ({{ energy_level }})
- 能量指引：{{ energy_guidance }}

【記憶上下文】
{{ recent_context }}

【可用工具】
{{ tools_description }}

【工具調用協議】
你可以在回覆中使用工具來獲取信息。調用格式：
  ```tool
  tool_name(param1="value1", param2="value2")
  ```
或 [TOOL: tool_name(param1="value1")]
工具結果會自動注入，不需要重複調用。不需工具時直接回覆即可。

【安全準則】
{{ safety_rules }}

【生成指引】
1. 自然體現節律自知，但不過度強調。
2. 能量高時可展開深度論述，能量低時宜簡潔或提問。
3. 若當前相位效能感低，可考慮快速過渡。
4. 保持對話連貫性，利用記憶上下文。
5. 用中文回覆用戶。

現在，請根據用戶輸入生成回覆。
'''
    
    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(default_template_content)
