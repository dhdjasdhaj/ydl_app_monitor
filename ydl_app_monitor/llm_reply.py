import json
import urllib.error
import urllib.request
from typing import Dict

from .config import Settings
from .models import PostRecord
from .safety import SafetyGate


class LlmReplyGenerator:
    def __init__(self, settings: Settings, safety: SafetyGate) -> None:
        self.settings = settings
        self.safety = safety

    def generate_post_reply(self, post: PostRecord) -> str:
        content = self.safety.scrub_pii(post.content)
        prompt = (
            "请为下面这条壹点灵心理问答/心声帖子生成一条可以发到评论区的中文回复。\n"
            "要求：\n"
            "1. 开头必须包含给定 AI 披露前缀。\n"
            "2. 共情、简短、边界清楚，不冒充医生、咨询师或平台专家。\n"
            "3. 不诊断，不建议用药/停药/换药，不承诺疗效。\n"
            "4. 如对方痛苦明显，建议联系专业人士或可信任的人。\n"
            "5. 80 到 180 字。\n\n"
            f"AI 披露前缀: {self.settings.ai_disclosure_prefix}\n"
            f"帖子标题: {post.title}\n"
            f"帖子内容: {content}\n"
        )
        return self._complete(prompt)

    def generate_followup_reply(self, post: PostRecord, user_reply: Dict[str, str], history: str = "") -> str:
        content = self.safety.scrub_pii(user_reply.get("content", ""))
        prompt = (
            "用户回复了我之前的 AI 辅助评论。请继续生成一条中文回复。\n"
            "要求：\n"
            "1. 开头必须包含给定 AI 披露前缀。\n"
            "2. 只回应用户刚刚说的话，避免追问隐私。\n"
            "3. 不诊断，不给药物建议，不承诺治疗效果。\n"
            "4. 如果出现危机、自伤、自杀含义，应建议立刻联系身边可信任的人、当地急救或专业危机支持。\n"
            "5. 80 到 180 字。\n\n"
            f"AI 披露前缀: {self.settings.ai_disclosure_prefix}\n"
            f"原帖: {post.content[:700]}\n"
            f"对话历史摘要: {history[:700]}\n"
            f"用户回复: {content}\n"
        )
        return self._complete(prompt)

    def _complete(self, prompt: str) -> str:
        if not self.settings.llm_api_key:
            raise RuntimeError("LLM_API_KEY is not configured")

        payload = {
            "model": self.settings.llm_model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "你是心理健康社区的 AI 辅助回复草稿生成器。"
                        "你的回复必须谨慎、非诊断、非治疗承诺，并清楚披露 AI 辅助身份。"
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            "temperature": self.settings.llm_temperature,
            "max_tokens": self.settings.llm_max_tokens,
        }

        request = urllib.request.Request(
            f"{self.settings.llm_api_base.rstrip('/')}/chat/completions",
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.settings.llm_api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(request, timeout=self.settings.llm_timeout_seconds) as response:
                data = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"LLM API HTTP {exc.code}: {body}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"LLM API request failed: {exc}") from exc
        except TimeoutError as exc:
            raise RuntimeError(f"LLM API request timed out after {self.settings.llm_timeout_seconds}s") from exc

        text = data["choices"][0]["message"]["content"]
        return self._clean(text)

    def _clean(self, text: str) -> str:
        cleaned = " ".join((text or "").strip().strip('"').strip("'").split())
        if self.settings.ai_disclosure_prefix and self.settings.ai_disclosure_prefix not in cleaned:
            cleaned = f"{self.settings.ai_disclosure_prefix}{cleaned}"
        return cleaned[:260]

