"""Core humanizer model: loads an LLM and provides text humanization."""

from __future__ import annotations

import concurrent.futures
import logging
import random
import re
import time
from typing import Any

import numpy as np

from config import MLConfig

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Simple word-level substitution tables used as a fallback when no model is
# available.  Maps are intentionally small; the fallback is a last resort.
# ---------------------------------------------------------------------------
_FALLBACK_SYNONYMS: dict[str, list[str]] = {
    "utilize": ["use", "employ"],
    "implement": ["carry out", "put into practice"],
    "facilitate": ["help", "make easier"],
    "demonstrate": ["show", "illustrate"],
    "subsequently": ["then", "later"],
    "additionally": ["also", "besides"],
    "furthermore": ["moreover", "in addition"],
    "however": ["but", "yet", "still"],
    "therefore": ["so", "thus", "hence"],
    "approximately": ["about", "roughly", "around"],
    "sufficient": ["enough"],
    "commence": ["begin", "start"],
    "terminate": ["end", "stop"],
    "endeavor": ["try", "attempt"],
    "obtain": ["get", "acquire"],
    "provide": ["give", "offer"],
    "regarding": ["about", "concerning"],
    "numerous": ["many", "a lot of"],
    "significant": ["important", "major"],
    "establish": ["set up", "create"],
    "comprehensive": ["thorough", "complete", "full"],
    "crucial": ["key", "vital", "essential"],
    "enhance": ["improve", "boost", "strengthen"],
    "ensure": ["make sure", "guarantee"],
    "exhibit": ["show", "display"],
    "fundamental": ["basic", "core", "essential"],
    "generate": ["create", "produce", "make"],
    "indicate": ["show", "suggest", "point to"],
    "methodology": ["method", "approach"],
    "optimize": ["improve", "refine"],
    "paradigm": ["model", "framework", "pattern"],
    "paramount": ["crucial", "vital", "key"],
    "perpetuate": ["continue", "maintain", "keep up"],
    "predominantly": ["mainly", "mostly", "largely"],
    "prioritize": ["focus on", "put first"],
    "proliferation": ["spread", "growth", "increase"],
    "robust": ["strong", "solid", "sturdy"],
    "streamline": ["simplify", "make easier"],
    "substantive": ["meaningful", "real", "solid"],
    "underscore": ["highlight", "stress", "emphasize"],
    "multifaceted": ["complex", "varied", "diverse"],
    "leverage": ["use", "take advantage of"],
}


class HumanizerModel:
    """Wraps an instruction-tuned LLM for text humanization.

    Supports two backends:
    * **transformers** - ``AutoModelForCausalLM`` (default)
    * **vLLM** - ``vllm.LLM`` (when ``MLConfig.USE_VLLM`` is ``True``)

    When neither backend can load the configured model the class falls back to
    a simple synonym-replacement strategy so the service stays available.
    """

    def __init__(
        self,
        model_name: str | None = None,
        device: str | None = None,
    ) -> None:
        self.model_name = model_name or MLConfig.MODEL_NAME
        self.device = device or MLConfig.resolve_device()
        self.model: Any | None = None
        self.tokenizer: Any | None = None
        self.embedding_model: Any | None = None
        self._vllm_engine: Any | None = None
        self._loaded = False
        self._fallback_mode = False

    # ------------------------------------------------------------------
    # Loading
    # ------------------------------------------------------------------

    def load(self) -> None:
        """Load the generation model and the sentence-embedding model."""
        self._load_generator()
        self._load_embedding_model()

    def _load_generator(self) -> None:
        """Attempt to load the generation model with cascading fallbacks."""
        if MLConfig.USE_VLLM:
            try:
                self._load_vllm()
                return
            except Exception as exc:
                logger.warning("vLLM load failed (%s), falling back to transformers", exc)

        # Transformers primary model
        try:
            self._load_transformers(self.model_name)
            return
        except Exception as exc:
            logger.warning(
                "Primary model %s failed (%s), trying fallback %s",
                self.model_name,
                exc,
                MLConfig.FALLBACK_MODEL_NAME,
            )

        # Transformers fallback model
        try:
            self._load_transformers(MLConfig.FALLBACK_MODEL_NAME)
            return
        except Exception as exc:
            logger.warning(
                "Fallback model %s also failed (%s). Running in synonym-replacement mode.",
                MLConfig.FALLBACK_MODEL_NAME,
                exc,
            )

        # Last resort
        self._fallback_mode = True
        self._loaded = True

    def _load_vllm(self) -> None:
        from vllm import LLM  # type: ignore[import-untyped]

        self._vllm_engine = LLM(
            model=self.model_name,
            dtype="auto",
            max_model_len=MLConfig.MAX_TOKENS * 2,
        )
        self._loaded = True
        logger.info("vLLM engine loaded: %s", self.model_name)

    def _load_transformers(self, name: str) -> None:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer  # type: ignore[import-untyped]

        self.tokenizer = AutoTokenizer.from_pretrained(name, trust_remote_code=True)
        self.model = AutoModelForCausalLM.from_pretrained(
            name,
            torch_dtype=torch.float16 if self.device == "cuda" else torch.float32,
            device_map=self.device if self.device != "cpu" else None,
            trust_remote_code=True,
        )
        if self.device == "cpu":
            self.model = self.model.to("cpu")
        self.model.eval()
        self.model_name = name
        self._loaded = True
        logger.info("Transformers model loaded: %s on %s", name, self.device)

    def _load_embedding_model(self) -> None:
        try:
            from sentence_transformers import SentenceTransformer  # type: ignore[import-untyped]

            self.embedding_model = SentenceTransformer(MLConfig.EMBEDDING_MODEL)
            logger.info("Embedding model loaded: %s", MLConfig.EMBEDDING_MODEL)
        except Exception as exc:
            logger.warning("Embedding model failed to load (%s). Similarity will default to 0.", exc)

    # ------------------------------------------------------------------
    # Prompt construction
    # ------------------------------------------------------------------

    @staticmethod
    def build_prompt(
        text: str,
        language: str = "en",
        readability: str = "college",
        purpose: str = "general",
        intensity: float = 0.5,
    ) -> str:
        """Build an instruction prompt that guides the LLM to humanize *text*."""
        intensity_desc = (
            "minimally altered, keeping most phrasing intact"
            if intensity < 0.3
            else (
                "moderately rewritten for a natural human voice"
                if intensity < 0.7
                else "heavily paraphrased with diverse vocabulary and sentence structures"
            )
        )

        return (
            f"[INST] You are an expert human writer. Rewrite the following text so it "
            f"reads as though a skilled human wrote it from scratch. "
            f"The result should be {intensity_desc}. "
            f"Target readability: {readability}. "
            f"Writing purpose: {purpose}. "
            f"Language: {language}. "
            f"Preserve the original meaning accurately.\n\n"
            f"TEXT:\n{text}\n\n"
            f"REWRITTEN TEXT:\n[/INST]"
        )

    # ------------------------------------------------------------------
    # Generation
    # ------------------------------------------------------------------

    def generate(
        self,
        prompt: str,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> str:
        """Run inference and return generated text."""
        temperature = temperature if temperature is not None else MLConfig.TEMPERATURE
        max_tokens = max_tokens if max_tokens is not None else MLConfig.MAX_TOKENS

        if self._fallback_mode:
            # Extract the raw user text from the prompt
            return self._fallback_generate(prompt)

        if self._vllm_engine is not None:
            return self._generate_vllm(prompt, temperature, max_tokens)

        return self._generate_transformers(prompt, temperature, max_tokens)

    def _generate_vllm(self, prompt: str, temperature: float, max_tokens: int) -> str:
        from vllm import SamplingParams  # type: ignore[import-untyped]

        params = SamplingParams(
            temperature=temperature,
            top_p=MLConfig.TOP_P,
            max_tokens=max_tokens,
            repetition_penalty=MLConfig.REPETITION_PENALTY,
        )
        outputs = self._vllm_engine.generate([prompt], params)
        return outputs[0].outputs[0].text.strip()

    # Maximum time (seconds) allowed for a single model.generate() call
    GENERATE_TIMEOUT: int = 60

    def _generate_transformers(self, prompt: str, temperature: float, max_tokens: int) -> str:
        import torch

        inputs = self.tokenizer(prompt, return_tensors="pt", truncation=True, max_length=2048)
        inputs = {k: v.to(self.model.device) for k, v in inputs.items()}

        def _run_generate() -> str:
            with torch.no_grad():
                output_ids = self.model.generate(
                    **inputs,
                    max_new_tokens=max_tokens,
                    temperature=temperature,
                    top_p=MLConfig.TOP_P,
                    repetition_penalty=MLConfig.REPETITION_PENALTY,
                    do_sample=True,
                    pad_token_id=self.tokenizer.eos_token_id,
                )
            generated_ids = output_ids[0][inputs["input_ids"].shape[1]:]
            return self.tokenizer.decode(generated_ids, skip_special_tokens=True).strip()

        try:
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                future = executor.submit(_run_generate)
                return future.result(timeout=self.GENERATE_TIMEOUT)
        except concurrent.futures.TimeoutError:
            logger.warning(
                "model.generate() timed out after %ds. Falling back to synonym replacement.",
                self.GENERATE_TIMEOUT,
            )
            return self._fallback_generate(prompt)

    # ------------------------------------------------------------------
    # Fallback synonym-replacement generator
    # ------------------------------------------------------------------

    def _fallback_generate(self, prompt: str) -> str:
        """Simple word substitution when no ML model is available."""
        # Try to extract the user text from the prompt template
        match = re.search(r"TEXT:\n(.+?)\n\nREWRITTEN TEXT:", prompt, re.DOTALL)
        text = match.group(1) if match else prompt

        words = text.split()
        result: list[str] = []
        for word in words:
            lower = word.lower().strip(".,!?;:")
            if lower in _FALLBACK_SYNONYMS and random.random() < 0.6:
                replacement = random.choice(_FALLBACK_SYNONYMS[lower])
                # Preserve original capitalisation of the first letter
                if word[0].isupper():
                    replacement = replacement.capitalize()
                # Preserve trailing punctuation
                trailing = ""
                for ch in reversed(word):
                    if ch in ".,!?;:":
                        trailing = ch + trailing
                    else:
                        break
                result.append(replacement + trailing)
            else:
                result.append(word)
        return " ".join(result)

    # ------------------------------------------------------------------
    # Semantic similarity
    # ------------------------------------------------------------------

    # Fallback similarity value returned when the embedding model is unavailable.
    # -1.0 signals to callers that this is a placeholder, not a real measurement.
    _SIMILARITY_FALLBACK: float = -1.0

    def compute_similarity(self, original: str, humanized: str) -> float:
        """Return cosine similarity between sentence embeddings (0-1).

        Returns ``_SIMILARITY_FALLBACK`` (negative) when the embedding model is
        not available so callers can distinguish a real score from a fallback.
        """
        if self.embedding_model is None:
            logger.warning(
                "Embedding model unavailable; returning fallback similarity %.1f",
                self._SIMILARITY_FALLBACK,
            )
            return self._SIMILARITY_FALLBACK
        try:
            embeddings = self.embedding_model.encode([original, humanized])
            vec_a, vec_b = embeddings[0], embeddings[1]
            cosine = float(
                np.dot(vec_a, vec_b) / (np.linalg.norm(vec_a) * np.linalg.norm(vec_b) + 1e-10)
            )
            return max(0.0, min(1.0, cosine))
        except Exception as exc:
            logger.warning("Similarity computation failed: %s. Returning fallback.", exc)
            return self._SIMILARITY_FALLBACK

    # ------------------------------------------------------------------
    # Status helpers
    # ------------------------------------------------------------------

    def unload(self) -> None:
        """Release model resources and free GPU/CPU memory."""
        import gc

        if self._vllm_engine is not None:
            del self._vllm_engine
            self._vllm_engine = None
            logger.info("vLLM engine unloaded")

        if self.model is not None:
            del self.model
            self.model = None
            logger.info("Generation model unloaded")

        if self.tokenizer is not None:
            del self.tokenizer
            self.tokenizer = None

        if self.embedding_model is not None:
            del self.embedding_model
            self.embedding_model = None
            logger.info("Embedding model unloaded")

        self._loaded = False
        self._fallback_mode = False

        gc.collect()
        try:
            import torch
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
                logger.info("CUDA cache cleared")
        except ImportError:
            pass

    @property
    def is_loaded(self) -> bool:
        return self._loaded

    @property
    def is_fallback(self) -> bool:
        return self._fallback_mode
