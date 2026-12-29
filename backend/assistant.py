"""Extractive RAG with a local Model2Vec embedding table and FAISS."""

from pathlib import Path
import re
import faiss
import numpy as np
from tokenizers import Tokenizer
from langchain_core.documents import Document
from langchain_core.runnables import RunnableLambda

root = Path("knowledge")
tokenizer = Tokenizer.from_file(str(root / "tokenizer.json"))
vectors = np.load(root / "vectors.npy", mmap_mode="r")
docs = []
for block in (root / "retail.md").read_text(encoding="utf8").split("## ")[1:]:
    header, passage = block.strip().split(chr(10), 1)
    title, source, aliases, *url = header.split(" | ")
    docs.append(
        Document(
            page_content=passage,
            metadata={
                "title": title,
                "source": source,
                "aliases": aliases,
                "url": url[0] if url else None,
            },
        )
    )


def embed(text):
    ids = tokenizer.encode(text, add_special_tokens=False).ids
    vector = (
        vectors[ids].astype("float32").mean(axis=0)
        if ids
        else np.zeros(vectors.shape[1], dtype="float32")
    )
    return vector / max(np.linalg.norm(vector), 1e-9)


index = faiss.IndexFlatIP(vectors.shape[1])
index.add(
    np.stack(
        [
            embed(
                d.metadata["title"] + " " + d.metadata["aliases"] + " " + d.page_content
            )
            for d in docs
        ]
    )
)


def retrieve(question):
    query = " ".join(
        t
        for t in re.findall("[a-z]+", question.lower())
        if t
        not in "a an the how do i what is are we should can my our to for and this please explain calculate".split()
    )
    if not query:
        return None
    scores, indices = index.search(embed(query)[None, :], len(docs))
    ranked = []
    for score, idx in zip(scores[0], indices[0]):
        doc = docs[idx]
        title = doc.metadata["title"].lower()
        tags = set((title + " " + doc.metadata["aliases"]).split())
        match = len(tags.intersection(query.split())) / len(set(query.split()))
        ranked.append((float(score) + 0.45 * match + 0.4 * (title in query), int(idx)))
    best, idx = max(ranked)
    return docs[idx] if best >= 0.43 else None


def compose(doc):
    if doc is None:
        return dict(
            answer="No supporting passage found. Try average order value, pricing, stock turnover or top products.",
            source="No match",
        )
    return dict(
        answer=doc.page_content,
        source=doc.metadata["source"] + " · " + doc.metadata["title"],
        url=doc.metadata["url"],
    )


chain = RunnableLambda(retrieve) | RunnableLambda(compose)
