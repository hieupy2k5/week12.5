from __future__ import annotations

import hashlib
import math
import re
import unicodedata

import numpy as np
from langchain_core.embeddings import Embeddings

from src.config import EMBEDDING_DIM


TOKEN_PATTERN = re.compile(r"\w+", flags=re.UNICODE)


class HashEmbeddings(Embeddings):
    """Offline embeddings based on hashing trick for deterministic demos."""

    def __init__(self, dimension: int = EMBEDDING_DIM) -> None:
        self.dimension = dimension

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed(text).tolist() for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed(text).tolist()

    def _embed(self, text: str) -> np.ndarray:
        vector = np.zeros(self.dimension, dtype=np.float32)
        normalized = unicodedata.normalize("NFKC", text.lower())
        tokens = TOKEN_PATTERN.findall(normalized)
        features = tokens + self._char_ngrams(normalized, n=3)
        for feature in features:
            digest = hashlib.sha256(feature.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], byteorder="big") % self.dimension
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vector[index] += sign

        norm = float(np.linalg.norm(vector))
        if math.isclose(norm, 0.0):
            return vector
        return vector / norm

    @staticmethod
    def _char_ngrams(text: str, n: int) -> list[str]:
        compact = re.sub(r"\s+", " ", text)
        if len(compact) < n:
            return [compact] if compact else []
        return [compact[index : index + n] for index in range(len(compact) - n + 1)]
