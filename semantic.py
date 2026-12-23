"""Optional local sentence embeddings. No network calls."""
from functools import lru_cache

from fetch_model import ROOT


@lru_cache(maxsize=1)
def model():
    import onnxruntime as ort
    from tokenizers import Tokenizer

    tokenizer = Tokenizer.from_file(str(ROOT / "tokenizer.json"))
    tokenizer.enable_truncation(max_length=128)
    tokenizer.enable_padding(pad_id=1, pad_token="<pad>")
    settings = ort.SessionOptions()
    settings.intra_op_num_threads = 3
    engine = ort.InferenceSession(str(ROOT / "model_quantized.onnx"), settings,
                                  providers=["CPUExecutionProvider"])
    return tokenizer, engine


def similarities(query, texts):
    import numpy as np

    tokenizer, engine = model()
    vectors = []
    items = [query] + texts
    for start in range(0, len(items), 6):
        batch = tokenizer.encode_batch(items[start:start+6])
        inputs = {key: np.array([getattr(row, field) for row in batch], dtype=np.int64)
                  for key, field in (("input_ids", "ids"), ("attention_mask", "attention_mask"),
                                     ("token_type_ids", "type_ids"))}
        raw = engine.run(None, {v.name: inputs[v.name] for v in engine.get_inputs()})[0]
        mask = inputs["attention_mask"][:, :, None]
        pooled = (raw * mask).sum(axis=1) / mask.sum(axis=1)
        vectors.extend(pooled / np.maximum(np.linalg.norm(pooled, axis=1, keepdims=True), 1e-8))
    return [float(v @ vectors[0]) for v in vectors[1:]]
