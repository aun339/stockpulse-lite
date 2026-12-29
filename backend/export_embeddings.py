"""Optional offline build step. Run with model2vec 0.13.0 to refresh bundled vectors."""

from model2vec import StaticModel
from pathlib import Path
import numpy as np
import sys

model = StaticModel.from_pretrained(
    sys.argv[1] if len(sys.argv) > 1 else "minishlab/potion-base-8M"
)
dest = Path("knowledge")
dest.mkdir(exist_ok=True)
model.tokenizer.save(str(dest / "tokenizer.json"))
np.save(dest / "vectors.npy", model.embedding.astype(np.float16))
