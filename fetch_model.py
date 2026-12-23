"""Install pinned multilingual MiniLM weights in the project virtual environment."""
import hashlib
from pathlib import Path
import requests

ROOT = Path(__file__).parent / ".venv" / "minilm"
BASE = "https://huggingface.co/Xenova/paraphrase-multilingual-MiniLM-L12-v2/resolve/"
REV = "2c4055b12046f11709e9df2c122e59ffbdc2f900"
FILES = {
    "onnx/model_quantized.onnx": "66fc00f5f29afcaff34092e1bdd20008ca3918265a82fb9695a551e510cc4ebc",
    "tokenizer.json": "b60b6b43406a48bf3638526314f3d232d97058bc93472ff2de930d43686fa441",
}


def install():
    ROOT.mkdir(exist_ok=True, parents=True)
    for name, digest in FILES.items():
        path = ROOT / Path(name).name
        if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == digest:
            continue
        with requests.get(BASE + REV + "/" + name, timeout=90) as response:
            response.raise_for_status()
            if hashlib.sha256(response.content).hexdigest() != digest:
                raise ValueError("Unexpected model file")
            path.write_bytes(response.content)
            print(name, "verified", flush=True)


if __name__ == "__main__":
    install()
