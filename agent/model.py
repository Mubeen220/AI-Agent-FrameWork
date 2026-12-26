"""Runs an open language model on this computer with Hugging Face Transformers."""
import os

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, DynamicCache

DEFAULT_MODEL = "Qwen/Qwen2.5-1.5B-Instruct"


class LocalModel:
    def __init__(self, name=None):
        self.name = name or os.environ.get("AGENT_MODEL", DEFAULT_MODEL)
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.tokenizer = AutoTokenizer.from_pretrained(self.name)
        self.model = AutoModelForCausalLM.from_pretrained(self.name, dtype="auto").to(self.device)
        self.cache = DynamicCache()
        self.cached_ids = []

    def _reuse_cache(self, ids):
        """Keep the part of the last prompt that this one repeats.

        Every prompt starts with the same instructions and tool list. Reading them
        once instead of every time makes later answers several times faster on a CPU.
        """
        shared = 0
        limit = min(len(self.cached_ids), len(ids) - 1, self.cache.get_seq_length())
        while shared < limit and self.cached_ids[shared] == ids[shared]:
            shared += 1
        if shared:
            self.cache.crop(shared - self.cache.get_seq_length())
        else:
            self.cache = DynamicCache()

    def __call__(self, messages, tool_schemas):
        inputs = self.tokenizer.apply_chat_template(
            messages, tools=tool_schemas, add_generation_prompt=True,
            return_tensors="pt", return_dict=True,
        ).to(self.device)
        self._reuse_cache(inputs["input_ids"][0].tolist())
        with torch.inference_mode():
            # Greedy decoding: the same question gives the same tool choice.
            output = self.model.generate(
                **inputs, cache=self.cache, max_new_tokens=200, do_sample=False,
                temperature=None, top_p=None, top_k=None,
            )
        self.cached_ids = output[0].tolist()
        new_tokens = output[0, inputs["input_ids"].shape[1]:]
        return self.tokenizer.decode(new_tokens, skip_special_tokens=True)
