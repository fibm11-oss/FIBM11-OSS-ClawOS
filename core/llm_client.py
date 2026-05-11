"""
LLM 客戶端模組 (LLM Client Module) — V2 重寫版
================================================

統一封裝對各種 LLM 後端的調用：
- llama_cpp: 直接用 llama-cpp-python 載入 GGUF 模型（推薦，零依賴）
- openai_compatible: OpenAI 相容 API（LM Studio、Ollama、vLLM 等）
- mock: 模擬模式（測試用）

Author: Q1Agent Team
Version: 2.1.0
"""

import time
import random
import logging
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

logger = logging.getLogger("q1.llm")


# ── Enums & Data Classes ──────────────────────────────────────

class LLMProvider(Enum):
    """LLM 後端類型"""
    LLAMA_CPP = "llama_cpp"           # llama-cpp-python 直接載入 GGUF
    OPENAI_COMPATIBLE = "openai_compatible"  # OpenAI 相容 API
    OPENAI = "openai"                 # OpenAI 官方 API
    OLLAMA = "ollama"                 # Ollama 本地服務
    MOCK = "mock"                     # 模擬模式


@dataclass
class LLMResponse:
    """LLM 回應數據類"""
    content: str
    model: str
    provider: str
    usage: Dict[str, int]
    finish_reason: str
    latency: float
    raw_response: Optional[Dict] = None


# ── Errors ─────────────────────────────────────────────────────

class LLMError(Exception):
    """LLM 調用錯誤"""
    pass

class RateLimitError(LLMError):
    """速率限制錯誤"""
    pass

class ServiceUnavailableError(LLMError):
    """服務不可用錯誤"""
    pass

class ModelLoadError(LLMError):
    """模型載入錯誤"""
    pass


# ── Main Client ───────────────────────────────────────────────

class LLMClient:
    """
    統一 LLM 客戶端

    支援三種後端模式：
    1. llama_cpp — 直接載入 GGUF，最簡單
    2. openai_compatible — 接 LM Studio / Ollama / vLLM 等
    3. mock — 無需模型，用於測試

    Usage:
        # llama-cpp-python 直接載入
        client = LLMClient(
            provider="llama_cpp",
            model_path="C:/models/Qwen3.6-27B-Q4_K_M.gguf"
        )

        # OpenAI 相容 API（LM Studio）
        client = LLMClient(
            provider="openai_compatible",
            base_url="http://localhost:1234/v1",
            model="Qwen3.6-27B"
        )
    """

    def __init__(
        self,
        provider: str = "llama_cpp",
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        base_url: Optional[str] = None,
        model_path: Optional[str] = None,
        n_ctx: int = 8192,
        n_gpu_layers: int = -1,     # -1 = 全部載入 GPU
        max_retries: int = 3,
        timeout: int = 300,
        mmproj_path: Optional[str] = None,  # 多模態視覺投影
        verbose: bool = False,
    ):
        self.provider_name = provider.lower()
        self.provider = self._parse_provider(provider)
        self.api_key = api_key
        self.model = model or "qwen3.6-27b"
        self.base_url = base_url
        self.model_path = model_path
        self.n_ctx = n_ctx
        self.n_gpu_layers = n_gpu_layers
        self.mmproj_path = mmproj_path
        self.max_retries = max_retries
        self.timeout = timeout
        self.verbose = verbose

        # 速率限制
        self.rate_limit_interval = 0.0  # 本地模型不需要限速
        self.last_call_time = 0.0

        # 統計
        self.stats = {
            "total_calls": 0,
            "successful_calls": 0,
            "failed_calls": 0,
            "total_tokens": 0,
        }

        # 後端實例
        self._backend = None
        self._backend_ready = False

        # 惰性初始化後端
        self._lazy_init()

    # ── Provider 解析 ─────────────────────────────────────────

    def _parse_provider(self, provider: str) -> LLMProvider:
        """解析提供商名稱"""
        p = provider.lower().strip()
        mapping = {
            "llama_cpp": LLMProvider.LLAMA_CPP,
            "llama-cpp": LLMProvider.LLAMA_CPP,
            "llamacpp": LLMProvider.LLAMA_CPP,
            "llama.cpp": LLMProvider.LLAMA_CPP,
            "openai_compatible": LLMProvider.OPENAI_COMPATIBLE,
            "openai-compatible": LLMProvider.OPENAI_COMPATIBLE,
            "openai": LLMProvider.OPENAI,
            "ollama": LLMProvider.OLLAMA,
            "local": LLMProvider.LLAMA_CPP,  # 向後相容
            "llama": LLMProvider.LLAMA_CPP,
            "mock": LLMProvider.MOCK,
        }
        return mapping.get(p, LLMProvider.LLAMA_CPP)

    # ── 後端初始化 ────────────────────────────────────────────

    def _lazy_init(self):
        """惰性初始化後端"""
        try:
            if self.provider == LLMProvider.LLAMA_CPP:
                self._init_llama_cpp()
            elif self.provider in (LLMProvider.OPENAI_COMPATIBLE, LLMProvider.OPENAI, LLMProvider.OLLAMA):
                self._init_http_client()
            elif self.provider == LLMProvider.MOCK:
                self._backend_ready = True
                logger.info("[LLM] Mock 模式已啟動")
        except Exception as e:
            logger.error(f"[LLM] 後端初始化失敗: {e}")
            if self.provider != LLMProvider.MOCK:
                logger.warning("[LLM] 降級到 Mock 模式")
                self.provider = LLMProvider.MOCK
                self._backend_ready = True

    def _init_llama_cpp(self):
        """初始化 llama-cpp-python 後端"""
        try:
            from llama_cpp import Llama
        except ImportError:
            raise ModelLoadError(
                "llama-cpp-python 未安裝。請執行：\n"
                "  pip install llama-cpp-python\n"
                "如需 Vulkan GPU 加速：\n"
                "  CMAKE_ARGS=\"-DGGML_VULKAN=on\" pip install llama-cpp-python --force-reinstall --no-cache-dir"
            )

        if not self.model_path:
            raise ModelLoadError("llama_cpp 模式需要指定 model_path（GGUF 檔案路徑）")

        gguf_path = Path(self.model_path)
        if not gguf_path.exists():
            raise ModelLoadError(f"模型檔案不存在: {gguf_path}")

        logger.info(f"[LLM] 正在載入模型: {gguf_path.name}")
        logger.info(f"[LLM] n_ctx={self.n_ctx}, n_gpu_layers={self.n_gpu_layers}")

        kwargs = {
            "model_path": str(gguf_path),
            "n_ctx": self.n_ctx,
            "n_gpu_layers": self.n_gpu_layers,
            "verbose": self.verbose,
        }

        # 多模態視覺投影（如有）
        if self.mmproj_path and Path(self.mmproj_path).exists():
            logger.info(f"[LLM] 載入多模態投影: {self.mmproj_path}")
            kwargs["chat_format"] = "chatml-function-calling"

        self._backend = Llama(**kwargs)
        self._backend_ready = True
        logger.info(f"[LLM] 模型載入完成: {self.model}")

    def _init_http_client(self):
        """初始化 HTTP 客戶端（OpenAI 相容 API）"""
        try:
            import urllib.request
            import urllib.error
            self._urllib = (urllib.request, urllib.error)
            self._backend_ready = True
            logger.info(f"[LLM] HTTP 客戶端就緒: {self.base_url or 'default'}")
        except ImportError:
            raise LLMError("urllib 不可用")

    # ── 公開介面 ──────────────────────────────────────────────

    def chat(
        self,
        messages: List[Dict[str, str]],
        params: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        發送對話請求

        Args:
            messages: 消息列表 [{"role": "user", "content": "..."}]
            params: 生成參數（temperature, top_p, max_tokens 等）

        Returns:
            str: 回應內容
        """
        if not self._backend_ready:
            return "[LLM 未就緒] 請檢查模型配置。"

        response = self._send_request(messages, params)
        return response.content

    def _send_request(
        self,
        messages: List[Dict[str, str]],
        params: Optional[Dict[str, Any]] = None
    ) -> LLMResponse:
        """發送請求（含重試邏輯）"""
        self._enforce_rate_limit()
        params = params or {}
        start_time = time.time()

        for attempt in range(self.max_retries):
            try:
                response = self._do_request(messages, params)
                self.stats["successful_calls"] += 1
                self.stats["total_calls"] += 1
                self.last_call_time = time.time()

                if response.usage:
                    self.stats["total_tokens"] += response.usage.get("total_tokens", 0)

                return response

            except (RateLimitError, ServiceUnavailableError):
                wait_time = 2 ** attempt + random.uniform(0, 1)
                logger.warning(f"[LLM] 重試 {attempt + 1}/{self.max_retries}，等待 {wait_time:.1f}s")
                time.sleep(wait_time)

            except Exception as e:
                if attempt == self.max_retries - 1:
                    self.stats["failed_calls"] += 1
                    self.stats["total_calls"] += 1
                    raise LLMError(f"LLM 請求失敗（已重試 {self.max_retries} 次）: {e}")
                time.sleep(1)

        raise LLMError("達到最大重試次數")

    def _do_request(
        self,
        messages: List[Dict[str, str]],
        params: Dict[str, Any]
    ) -> LLMResponse:
        """路由到具體後端"""
        if self.provider == LLMProvider.LLAMA_CPP:
            return self._do_llama_cpp_request(messages, params)
        elif self.provider == LLMProvider.MOCK:
            return self._do_mock_request(messages, params)
        else:
            return self._do_http_request(messages, params)

    # ── llama-cpp-python 後端 ────────────────────────────────

    def _do_llama_cpp_request(
        self,
        messages: List[Dict[str, str]],
        params: Dict[str, Any]
    ) -> LLMResponse:
        """llama-cpp-python 直接推理"""
        start_time = time.time()
        llm = self._backend

        # 構建生成參數
        gen_kwargs = {
            "max_tokens": params.get("max_tokens", 2048),
            "temperature": params.get("temperature", 0.7),
            "top_p": params.get("top_p", 0.9),
            "top_k": params.get("top_k", 40),
            "repeat_penalty": params.get("repeat_penalty", 1.1),
            "stop": params.get("stop", ["<|im_end|>", "<|endoftext|>"]),
        }

        try:
            # 用 create_chat_completion 支援對話格式
            response = llm.create_chat_completion(
                messages=messages,
                **gen_kwargs
            )
        except Exception as e:
            # 如果 chat completion 失敗，降級到普通 completion
            logger.warning(f"[LLM] chat_completion 失敗，降級到普通 completion: {e}")
            prompt = self._messages_to_prompt(messages)
            try:
                response = llm.create_completion(
                    prompt=prompt,
                    **gen_kwargs
                )
            except Exception as e2:
                raise LLMError(f"llama.cpp 推理失敗: {e2}")

        latency = time.time() - start_time

        # 解析回應
        if isinstance(response, dict):
            choices = response.get("choices", [])
            content = choices[0].get("message", {}).get("content", "") if choices else ""
            usage = response.get("usage", {})
            finish_reason = choices[0].get("finish_reason", "stop") if choices else "stop"
        else:
            # create_completion 返回格式不同
            content = str(response)
            usage = {}
            finish_reason = "stop"

        return LLMResponse(
            content=content.strip(),
            model=self.model,
            provider=self.provider_name,
            usage={
                "total_tokens": usage.get("total_tokens", 0),
                "prompt_tokens": usage.get("prompt_tokens", 0),
                "completion_tokens": usage.get("completion_tokens", 0),
            },
            finish_reason=finish_reason,
            latency=latency,
            raw_response=response if isinstance(response, dict) else None,
        )

    # ── HTTP 後端（OpenAI 相容 / Ollama）────────────────────

    def _do_http_request(
        self,
        messages: List[Dict[str, str]],
        params: Dict[str, Any]
    ) -> LLMResponse:
        """OpenAI 相容 API 請求"""
        import urllib.request
        import urllib.error
        import json

        start_time = time.time()

        # 構建 URL
        if self.provider == LLMProvider.OLLAMA:
            base = (self.base_url or "http://localhost:11434").rstrip("/")
            url = f"{base}/api/chat"
        else:
            base = (self.base_url or "http://localhost:1234/v1").rstrip("/")
            url = f"{base}/chat/completions"

        # 構建 payload
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "temperature": params.get("temperature", 0.7),
            "top_p": params.get("top_p", 0.9),
            "max_tokens": params.get("max_tokens", 2048),
        }

        data = json.dumps(payload).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        req = urllib.request.Request(url, data=data, headers=headers)

        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                result = json.loads(resp.read().decode("utf-8"))
        except urllib.error.URLError as e:
            raise ServiceUnavailableError(f"API 連接失敗: {e}")

        latency = time.time() - start_time

        # Ollama 格式
        if self.provider == LLMProvider.OLLAMA:
            content = result.get("message", {}).get("content", "")
            usage = {
                "total_tokens": result.get("eval_count", 0) + result.get("prompt_eval_count", 0),
                "prompt_tokens": result.get("prompt_eval_count", 0),
                "completion_tokens": result.get("eval_count", 0),
            }
            finish_reason = "stop" if result.get("done", False) else "length"
        else:
            # OpenAI 相容格式
            choices = result.get("choices", [])
            content = choices[0].get("message", {}).get("content", "") if choices else ""
            usage = result.get("usage", {})
            finish_reason = choices[0].get("finish_reason", "stop") if choices else "stop"

        return LLMResponse(
            content=content.strip(),
            model=self.model,
            provider=self.provider_name,
            usage=usage,
            finish_reason=finish_reason,
            latency=latency,
            raw_response=result,
        )

    # ── Mock 後端 ─────────────────────────────────────────────

    def _do_mock_request(
        self,
        messages: List[Dict[str, str]],
        params: Dict[str, Any]
    ) -> LLMResponse:
        """模擬回覆（測試用）"""
        last_msg = ""
        for msg in reversed(messages):
            if msg.get("role") == "user":
                last_msg = msg.get("content", "")
                break

        mock_responses = [
            f"【模擬回覆】收到你的訊息：「{last_msg[:30]}...」—— Q1 正在學習中。",
            "【模擬回覆】這是一個來自 Q1Agent V2 的測試回覆。",
            "【模擬回覆】節律引擎運行中，六爻相位正常。",
        ]
        content = random.choice(mock_responses)

        return LLMResponse(
            content=content,
            model=self.model,
            provider=self.provider_name,
            usage={"total_tokens": 50, "prompt_tokens": 20, "completion_tokens": 30},
            finish_reason="stop",
            latency=0.01,
        )

    # ── 工具方法 ──────────────────────────────────────────────

    def _messages_to_prompt(self, messages: List[Dict[str, str]]) -> str:
        """將消息列表轉換為純文本 prompt（降級用）"""
        parts = []
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            if role == "system":
                parts.append(f"System: {content}")
            elif role == "user":
                parts.append(f"User: {content}")
            elif role == "assistant":
                parts.append(f"Assistant: {content}")
        parts.append("Assistant: ")
        return "\n\n".join(parts)

    def _enforce_rate_limit(self) -> None:
        """速率限制"""
        elapsed = time.time() - self.last_call_time
        if elapsed < self.rate_limit_interval:
            time.sleep(self.rate_limit_interval - elapsed)

    def get_stats(self) -> Dict[str, Any]:
        """獲取客戶端統計"""
        total = self.stats["total_calls"]
        return {
            **self.stats,
            "success_rate": self.stats["successful_calls"] / total if total > 0 else 0.0,
            "avg_tokens_per_call": self.stats["total_tokens"] / total if total > 0 else 0,
            "provider": self.provider_name,
            "model": self.model,
            "backend_ready": self._backend_ready,
        }

    def reset_stats(self) -> None:
        """重置統計"""
        self.stats = {
            "total_calls": 0,
            "successful_calls": 0,
            "failed_calls": 0,
            "total_tokens": 0,
        }

    def is_ready(self) -> bool:
        """後端是否就緒"""
        return self._backend_ready

    def get_model_info(self) -> Dict[str, Any]:
        """獲取模型資訊"""
        info = {
            "provider": self.provider_name,
            "model": self.model,
            "ready": self._backend_ready,
        }
        if self.provider == LLMProvider.LLAMA_CPP and self._backend:
            try:
                info["n_ctx"] = self._backend.n_ctx()
                info["n_gpu_layers"] = self.n_gpu_layers
                model_desc = self._backend.model_meta
                if model_desc:
                    info["model_description"] = str(model_desc.get("general.name", "unknown"))
            except Exception:
                pass
        return info
