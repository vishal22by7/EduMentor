import os
import logging
import time
from typing import Optional, Dict, Any
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)


class LLMProvider(ABC):
    
    @abstractmethod
    def generate(self, prompt: str, max_tokens: int = 600, temperature: float = 0.7) -> str:
        """Generate text from prompt."""
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """Check if provider is available and configured."""
        pass


class HuggingFaceProvider(LLMProvider):
    """Hugging Face Inference API"""
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        try:
            from huggingface_hub import InferenceClient
            
            self.client = InferenceClient(token=api_key)

            configured_model = os.getenv("HUGGINGFACE_MODEL", "").strip()
            configured_models = [
                m.strip() for m in os.getenv("HUGGINGFACE_MODELS", "").split(",") if m.strip()
            ]
            default_models = [
                "Qwen/Qwen2.5-7B-Instruct",
                "meta-llama/Llama-3.1-8B-Instruct",
                "mistralai/Mistral-7B-Instruct-v0.3",
            ]

            self.models = []
            if configured_model:
                self.models.append(configured_model)
            self.models.extend(configured_models)
            self.models.extend(default_models)

            # Deduplicate while preserving order
            self.models = list(dict.fromkeys(self.models))
            self.model = self.models[0]

            logger.info(
                f"✓ Hugging Face provider initialized via Hub API (primary model: {self.model})"
            )
        except ImportError:
            raise ImportError("Install huggingface-hub: pip install huggingface-hub")
    
    def generate(self, prompt: str, max_tokens: int = 600, temperature: float = 0.7) -> str:
        messages = [{"role": "user", "content": prompt}]
        last_error = None

        for index, model_name in enumerate(self.models):
            try:
                response = self.client.chat_completion(
                    messages=messages,
                    model=model_name,
                    max_tokens=max_tokens,
                    temperature=temperature,
                )

                if index > 0 and self.model != model_name:
                    logger.info(f"Switched Hugging Face chat model to {model_name}")
                self.model = model_name
                return response.choices[0].message.content.strip()

            except Exception as e:
                last_error = e
                error_text = str(e).lower()
                unsupported = (
                    "model_not_supported" in error_text
                    or "not supported" in error_text
                    or "supported task" in error_text
                )

                if unsupported and index < len(self.models) - 1:
                    logger.warning(
                        f"Model {model_name} unsupported by current HF provider routing; trying next fallback"
                    )
                    continue
                logger.error(f"Hugging Face API error with model {model_name}: {e}")
                raise

        raise RuntimeError(f"All configured Hugging Face models failed: {last_error}")
    
    def is_available(self) -> bool:
        try:
            test_response = self.generate("Say OK", max_tokens=10)
            return bool(test_response)
        except:
            return False


class GroqProvider(LLMProvider):
    """Groq provider using Llama 3.1 70B - SECONDARY PROVIDER."""
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        try:
            from groq import Groq
            self.client = Groq(api_key=api_key)
            self.model = "llama-3.1-70b-versatile"
            logger.info("✓ Groq provider initialized (Llama 3.1 70B)")
        except ImportError:
            raise ImportError("Install groq: pip install groq")
    
    def generate(self, prompt: str, max_tokens: int = 600, temperature: float = 0.7) -> str:
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=max_tokens,
                temperature=temperature,
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"Groq API error: {e}")
            raise
    
    def is_available(self) -> bool:
        try:
            test_response = self.generate("Say OK", max_tokens=10)
            return bool(test_response)
        except:
            return False


class LLMManager:
    
    def __init__(self):
        self.providers = []
        self.active_provider = None
        self._initialize_providers()
    
    def _initialize_providers(self):
        
        provider_order = os.getenv("LLM_PROVIDER_ORDER", "huggingface,groq").split(",")
        
        provider_configs = {
            "huggingface": (HuggingFaceProvider, "HUGGINGFACE_API_KEY"),
            "groq": (GroqProvider, "GROQ_API_KEY"),
        }
        
        for provider_name in provider_order:
            provider_name = provider_name.strip().lower()
            if provider_name not in provider_configs:
                continue
            
            provider_class, env_key = provider_configs[provider_name]
            api_key = os.getenv(env_key)
            
            if not api_key:
                logger.info(f"Skipping {provider_name}: {env_key} not set")
                continue
            
            try:
                logger.info(f"Attempting to initialize {provider_name} provider...")
                provider = provider_class(api_key)
                self.providers.append((provider_name, provider))
                logger.info(f"✓ Loaded {provider_name} provider")
            except Exception as e:
                logger.error(f"Failed to initialize {provider_name}: {e}")
                import traceback
                logger.error(traceback.format_exc())
        
        if not self.providers:
            raise ValueError(
                "No LLM providers available. You need either HUGGINGFACE_API_KEY or GROQ_API_KEY:\n"
                "  HUGGINGFACE (Recommended):\n"
                "    1. Go to https://huggingface.co/settings/tokens\n"
                "    2. Click 'Create new token'\n"
                "    3. Name it 'EduMentor' (select 'Read' role)\n"
                "    4. Copy the token (starts with hf_)\n"
                "    5. Add to .env: HUGGINGFACE_API_KEY=hf_your_token\n\n"
                "  GROQ (Alternative):\n"
                "    1. Go to https://console.groq.com/keys\n"
                "    2. Create an API key\n"
                "    3. Add to .env: GROQ_API_KEY=your_key"
            )
        
        self.active_provider = self.providers[0]
        logger.info(f"✓ Active LLM provider: {self.active_provider[0]}")
    
    def generate(self, prompt: str, max_tokens: int = 600, temperature: float = 0.7) -> str:

        errors = []
        
        for provider_name, provider in self.providers:
            try:
                logger.debug(f"Attempting generation with {provider_name}...")
                result = provider.generate(prompt, max_tokens, temperature)
                
                if self.active_provider[0] != provider_name:
                    logger.info(f"Switched to {provider_name} provider")
                    self.active_provider = (provider_name, provider)
                
                return result
                
            except Exception as e:
                error_msg = f"{provider_name}: {str(e)[:100]}"
                errors.append(error_msg)
                logger.warning(f"Provider {provider_name} failed: {e}")
                continue
        
        raise Exception(
            f"All LLM providers failed:\n" + "\n".join(f"  - {err}" for err in errors)
        )
    
    def get_active_provider(self) -> str:
        return self.active_provider[0] if self.active_provider else "none"
    
    def check_availability(self) -> Dict[str, bool]:
        results = {}
        for provider_name, provider in self.providers:
            try:
                results[provider_name] = provider.is_available()
            except:
                results[provider_name] = False
        return results


_llm_manager = None

def get_llm_manager() -> LLMManager:
    global _llm_manager
    if _llm_manager is None:
        _llm_manager = LLMManager()
    return _llm_manager


def generate_text(prompt: str, max_tokens: int = 600, temperature: float = 0.7) -> str:
    """Generate text using active LLM provider with fallback."""
    manager = get_llm_manager()
    return manager.generate(prompt, max_tokens, temperature)
