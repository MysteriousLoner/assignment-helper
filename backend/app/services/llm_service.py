import os
from cryptography.fernet import Fernet
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import LLMSetting


def _get_cipher() -> Fernet:
    key = os.getenv("ENCRYPTION_KEY")
    if not key:
        key = settings.jwt_secret.ljust(32, "Z")[:32]
        key = Fernet.generate_key() if not key else key.encode() if isinstance(key, str) else key
    if isinstance(key, str):
        key = key.encode()
    return Fernet(base64_encode(key))


def base64_encode(key: bytes) -> bytes:
    import base64
    return base64.urlsafe_b64encode(key.ljust(32, b"Z")[:32])


def encrypt_api_key(api_key: str) -> str:
    cipher = _get_cipher()
    return cipher.encrypt(api_key.encode()).decode()


def decrypt_api_key(encrypted: str) -> str:
    cipher = _get_cipher()
    return cipher.decrypt(encrypted.encode()).decode()


async def get_llm(user_id, db: AsyncSession):
    """Get a configured LLM instance for the given user."""
    result = await db.execute(select(LLMSetting).where(LLMSetting.user_id == user_id))
    setting = result.scalar_one_or_none()

    provider = (setting.provider if setting else settings.default_llm_provider).lower()
    model = (setting.model if setting else settings.default_llm_model)
    api_key = None
    if setting and setting.api_key_encrypted:
        api_key = decrypt_api_key(setting.api_key_encrypted)

    if provider == "openai":
        import openai
        client = openai.AsyncOpenAI(api_key=api_key or os.getenv("OPENAI_API_KEY"))
        return OpenAILLM(client, model)
    elif provider == "deepseek":
        import openai
        client = openai.AsyncOpenAI(
            api_key=api_key or os.getenv("DEEPSEEK_API_KEY"),
            base_url="https://api.deepseek.com",
        )
        return OpenAILLM(client, model)
    elif provider == "anthropic":
        import anthropic
        client = anthropic.AsyncAnthropic(api_key=api_key or os.getenv("ANTHROPIC_API_KEY"))
        return AnthropicLLM(client, model)
    else:
        import openai
        client = openai.AsyncOpenAI(api_key=api_key or os.getenv("OPENAI_API_KEY"), base_url=os.getenv("OPENAI_BASE_URL"))
        return OpenAILLM(client, model)


class OpenAILLM:
    def __init__(self, client, model: str):
        self.client = client
        self.model = model

    async def invoke(self, prompt: str, system: str | None = None) -> str:
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        response = await self.client.chat.completions.create(model=self.model, messages=messages)
        return response.choices[0].message.content or ""

    async def stream_invoke(self, prompt: str, system: str | None = None):
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        stream = await self.client.chat.completions.create(model=self.model, messages=messages, stream=True)
        async for chunk in stream:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content


class AnthropicLLM:
    def __init__(self, client, model: str):
        self.client = client
        self.model = model

    async def invoke(self, prompt: str, system: str | None = None) -> str:
        kwargs = {"max_tokens": 4096, "messages": [{"role": "user", "content": prompt}]}
        if system:
            kwargs["system"] = system
        response = await self.client.messages.create(model=self.model, **kwargs)
        return response.content[0].text if response.content else ""
