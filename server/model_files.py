"""Files required for inference, excluding the original OPUS checkpoint."""

from pathlib import Path

TRANSLATION = ("opus-int8/model.bin", "opus-int8/config.json", "opus-int8/shared_vocabulary.json")
RUNTIME = (
    *TRANSLATION,
    "opus/source.spm",
    "opus/target.spm",
    "whisper/model.bin",
    "whisper/config.json",
    "whisper/tokenizer.json",
    "whisper/vocabulary.txt",
    "kokoro/tokenizer.json",
    "kokoro/onnx/model_quantized.onnx",
    "kokoro/voices/pf_dora.bin",
    "kokoro/voices/pm_alex.bin",
    "kokoro/voices/pm_santa.bin",
)


def ready(directory: Path, files=RUNTIME) -> bool:
    return all((directory / name).is_file() and (directory / name).stat().st_size for name in files)
