"""Model HuggingFace transformers chạy cục bộ (4-bit nếu có GPU, LoRA cho bản fine-tuned).

Dự phòng khi không dùng Ollama; nạp lười để không tốn RAM/VRAM khi chạy bằng Ollama.
"""

import logging
from pathlib import Path
from typing import Dict, List

from src.common.io_utils import load_config
from src.core.config import resolve_config_path

logger = logging.getLogger(__name__)

# Cache nạp lười
_LLM_MODEL = None
_LLM_TOKENIZER = None
_LLM_IS_FINETUNED = None  # Track whether current loaded model is fine-tuned


def _ensure_llm(
    use_finetuned: bool = False,
    config_path: str = "configs/config.yaml",
):
    """Lazy-load LLM model và tokenizer.

    Hỗ trợ:
    - Base model: Qwen2.5-7B-Instruct (hoặc model khác trong config)
    - Fine-tuned model: Base + LoRA adapter từ models/llm_finetuned/

    Chiến lược loading cho GPU VRAM thấp (GTX 1650 4GB):
    1. Thử 4-bit quantization (bitsandbytes) — ~5GB RAM tổng
    2. Nếu không có bitsandbytes → device_map="auto" (CPU offloading)
    3. Fallback thuần CPU nếu không có CUDA

    Args:
        use_finetuned: True để load LoRA adapter trên base model.
        config_path: Đường dẫn config.yaml.
    """
    global _LLM_MODEL, _LLM_TOKENIZER, _LLM_IS_FINETUNED

    # Nếu model đã load đúng loại, skip
    if _LLM_MODEL is not None and _LLM_IS_FINETUNED == use_finetuned:
        return _LLM_MODEL, _LLM_TOKENIZER

    cfg_path = resolve_config_path(config_path)
    cfg = load_config(str(cfg_path))

    model_name = cfg.get("model", {}).get("llm_name", "Qwen/Qwen2.5-7B-Instruct")
    finetuned_path = cfg.get("model", {}).get("finetuned_path", "models/llm_finetuned")

    project_root = Path(__file__).resolve().parents[2]
    abs_finetuned_path = str((project_root / finetuned_path).resolve())

    logger.info("Loading LLM: %s (fine-tuned=%s)", model_name, use_finetuned)

    try:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        # Load tokenizer
        _LLM_TOKENIZER = AutoTokenizer.from_pretrained(
            model_name,
            trust_remote_code=True,
        )

        # Xác định chiến lược loading
        load_kwargs = {
            "trust_remote_code": True,
        }

        if torch.cuda.is_available():
            vram_gb = torch.cuda.get_device_properties(0).total_mem / (1024**3)
            logger.info("CUDA available — GPU: %s, VRAM: %.1f GB",
                        torch.cuda.get_device_name(0), vram_gb)

            # Chiến lược 1: 4-bit quantization (tốt nhất cho VRAM thấp)
            try:
                from transformers import BitsAndBytesConfig
                quantization_config = BitsAndBytesConfig(
                    load_in_4bit=True,
                    bnb_4bit_compute_dtype=torch.float16,
                    bnb_4bit_quant_type="nf4",
                    bnb_4bit_use_double_quant=True,
                )
                load_kwargs["quantization_config"] = quantization_config
                load_kwargs["device_map"] = "auto"
                logger.info("Using 4-bit quantization (NF4) for memory efficiency")
            except (ImportError, Exception) as e:
                logger.info("4-bit quantization not available (%s). Using auto device_map with FP16.", e)
                load_kwargs["torch_dtype"] = torch.float16
                load_kwargs["device_map"] = "auto"
        else:
            logger.info("No CUDA — using CPU with float32 (inference will be slower)")
            load_kwargs["torch_dtype"] = torch.float32
            load_kwargs["device_map"] = "cpu"

        # Load base model
        _LLM_MODEL = AutoModelForCausalLM.from_pretrained(
            model_name,
            **load_kwargs,
        )

        # Load LoRA adapter nếu fine-tuned
        if use_finetuned and Path(abs_finetuned_path).exists():
            try:
                from peft import PeftModel
                _LLM_MODEL = PeftModel.from_pretrained(
                    _LLM_MODEL,
                    abs_finetuned_path,
                )
                logger.info("✅ Loaded LoRA adapter from '%s'", abs_finetuned_path)
            except ImportError:
                logger.warning("peft not installed — cannot load fine-tuned adapter")
            except Exception as e:
                logger.warning("Failed to load LoRA adapter: %s", e)
        elif use_finetuned:
            logger.warning(
                "Fine-tuned path '%s' not found. Using base model.",
                abs_finetuned_path,
            )

        _LLM_MODEL.eval()
        _LLM_IS_FINETUNED = use_finetuned

        logger.info("✅ LLM loaded successfully: %s", model_name)
        return _LLM_MODEL, _LLM_TOKENIZER

    except ImportError as e:
        logger.error(
            "transformers/torch not installed. Install: pip install torch transformers. Error: %s", e
        )
        _LLM_MODEL = None
        _LLM_TOKENIZER = None
        return None, None
    except Exception as e:
        logger.error("Failed to load LLM: %s", e)
        _LLM_MODEL = None
        _LLM_TOKENIZER = None
        return None, None


def _generate_with_llm(
    model,
    tokenizer,
    messages: list[dict],
    max_new_tokens: int = 1024,
    temperature: float = 0.3,
    top_p: float = 0.9,
) -> str:
    """Sinh câu trả lời bằng LLM thật."""
    import torch

    # Apply chat template
    prompt_text = tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True,
    )

    # Tokenize
    device = next(model.parameters()).device
    inputs = tokenizer(
        prompt_text,
        return_tensors="pt",
        truncation=True,
        max_length=2048,
    ).to(device)

    input_length = inputs["input_ids"].shape[1]

    # Generate
    with torch.no_grad():
        gen_kwargs = {
            "max_new_tokens": max_new_tokens,
            "do_sample": temperature > 0,
            "top_p": top_p,
            "pad_token_id": tokenizer.pad_token_id or tokenizer.eos_token_id,
        }
        if temperature > 0:
            gen_kwargs["temperature"] = temperature

        outputs = model.generate(**inputs, **gen_kwargs)

    # Decode only the generated part (skip the prompt)
    generated_ids = outputs[0][input_length:]
    answer = tokenizer.decode(generated_ids, skip_special_tokens=True).strip()

    return answer


def is_loaded() -> bool:
    """Đã có model cục bộ nạp sẵn trong bộ nhớ chưa."""
    return _LLM_MODEL is not None
