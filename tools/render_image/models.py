"""Model weights for the render image and the RunPod payload (HF_HOME): only the files the code loads.
Chatterbox English (chatterbox/tts.py from_pretrained) needs 5 of the repo's 13.9 GB; Kokoro its v1.0 weights and voices."""
from huggingface_hub import snapshot_download as s

WANT = {
    "ResembleAI/chatterbox": ["ve.safetensors", "t3_cfg.safetensors", "s3gen.safetensors", "tokenizer.json", "conds.pt"],
    "hexgrad/Kokoro-82M": ["kokoro-v1_0.pth", "config.json", "voices/*"],
    "Systran/faster-whisper-small.en": None, "Systran/faster-whisper-small": None, "Systran/faster-whisper-base.en": None,
    "depth-anything/Depth-Anything-V2-Large-hf": ["*.json", "model.safetensors"],
    "caidas/swin2SR-realworld-sr-x4-64-bsrgan-psnr": ["*.json", "*.safetensors", "*.bin"],
}
for repo, pats in WANT.items():
    print(repo, s(repo, allow_patterns=pats), flush=True)
