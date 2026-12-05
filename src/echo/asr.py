"""Speech recognition systems under the fixed decoding protocol.

Interface
- Recognizer(system, adapter_dir=None): a system from configs/protocol.json.
  "A" is openai/whisper-small, "B" is MAdel121/whisper-small-egyptian-arabic
  and "C" is Whisper Small plus the LoRA adapter in adapter_dir. The other
  systems (Medium and the QLoRA variants) are listed in the protocol.
  A system with "quantization": "4bit" was trained with QLoRA: it is decoded
  the way it was trained, on the 4-bit NF4 base with the adapter attached
  unmerged. Every other adapter is merged into the base weights.
- Recognizer.transcribe(audio): the transcript of one 16 kHz mono array, or a
  list of transcripts for a list of arrays.
- Recognizer.info: model, revision, adapter, dtype and decoding settings, to
  be stored with every prediction file.
- addendum(): configs/protocol_addendum.json, systems added after the freeze
  (B2 candidates and Whisper Large-v3 Turbo), or None. Their decoding settings
  are the frozen ones from configs/protocol.json; protocol.json itself is
  never changed after the freeze.
- all_systems(): the frozen systems plus the addendum systems.
- addendum_hash(): hash of configs/protocol_addendum.json.

Decoding settings come only from configs/protocol.json (Arabic, transcribe,
beam size 5, no sampling, no timestamps, no prompt, no previous-text
conditioning) and are identical for every system. Clips are at most 20 s, so
every clip is decoded in a single 30 s window and no previous text exists to
condition on.
"""

import json
from pathlib import Path

import torch
from transformers import WhisperForConditionalGeneration, WhisperProcessor

from echo import paths, records


def protocol():
    return json.loads((paths.CONFIG_DIR / "protocol.json").read_text(encoding="utf-8"))


def protocol_hash():
    return records.file_hash(paths.CONFIG_DIR / "protocol.json")


def addendum():
    f = paths.CONFIG_DIR / "protocol_addendum.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None


def addendum_hash():
    return records.file_hash(paths.CONFIG_DIR / "protocol_addendum.json")


def all_systems():
    systems = dict(protocol()["systems"])
    extra = (addendum() or {}).get("systems", {})
    clash = set(systems) & set(extra)
    if clash:
        raise ValueError(f"addendum systems {sorted(clash)} already exist in configs/protocol.json")
    systems.update(extra)
    return systems


def generation_settings(p=None):
    p = p or protocol()
    return {"language": p["language"], "task": p["task"], "num_beams": p["num_beams"],
            "do_sample": p["do_sample"], "return_timestamps": p["return_timestamps"]}


class Recognizer:
    def __init__(self, system, adapter_dir=None):
        p = protocol()
        spec = all_systems()[system]
        in_addendum = system not in p["systems"]
        revision = spec.get("revision")
        if spec["lora"] != (adapter_dir is not None):
            raise ValueError(f"system {system} {'needs' if spec['lora'] else 'takes no'} adapter_dir")
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.dtype = getattr(torch, p["dtype"]) if self.device == "cuda" else torch.float32
        self.processor = WhisperProcessor.from_pretrained(spec["model"], revision=revision)
        quantized = spec.get("quantization") == "4bit"
        if quantized:
            if self.device != "cuda":
                raise RuntimeError(f"system {system} is 4-bit and needs a CUDA GPU")
            from transformers import BitsAndBytesConfig
            bnb = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                                     bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=self.dtype)
            model = WhisperForConditionalGeneration.from_pretrained(
                spec["model"], revision=revision, quantization_config=bnb, device_map={"": 0},
                torch_dtype=self.dtype)
        else:
            model = WhisperForConditionalGeneration.from_pretrained(spec["model"], revision=revision,
                                                                    torch_dtype=self.dtype)
        revision = model.config._commit_hash
        adapter = None
        if adapter_dir is not None:
            from peft import PeftModel
            model = PeftModel.from_pretrained(model, adapter_dir)
            if not quantized:
                model = model.merge_and_unload()
            adapter = {"dir": str(adapter_dir), "sha256": records.dir_hash(Path(adapter_dir))}
        self.model = (model if quantized else model.to(self.device)).eval()
        self.settings = generation_settings(p)
        self.info = {"system": system, "model": spec["model"], "revision": revision,
                     "adapter": adapter, "quantization": spec.get("quantization"),
                     "dtype": str(self.dtype).replace("torch.", ""),
                     "device": self.device, "generation": self.settings,
                     "protocol_version": p["protocol_version"], "protocol_hash": protocol_hash()}
        if in_addendum:
            self.info["addendum_hash"] = addendum_hash()

    @torch.no_grad()
    def transcribe(self, audio):
        single = not isinstance(audio, list)
        batch = [audio] if single else audio
        feats = self.processor(batch, sampling_rate=16000, return_tensors="pt").input_features
        ids = self.model.generate(input_features=feats.to(self.device, self.dtype), **self.settings)
        texts = [t.strip() for t in self.processor.batch_decode(ids, skip_special_tokens=True)]
        return texts[0] if single else texts

