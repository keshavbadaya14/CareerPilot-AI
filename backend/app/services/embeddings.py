from functools import lru_cache

import numpy as np

from app.core.config import settings


EMBEDDING_DIMENSION = 384


@lru_cache(maxsize=1)
def get_embedding_model():

    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer(
        settings.EMBEDDING_MODEL,
        device="cpu"
    )

    if (
        model.get_sentence_embedding_dimension()
        != EMBEDDING_DIMENSION
    ):
        raise ValueError(
            "Embedding dimension must be 384"
        )

    return model


def encode_query(query: str) -> list[float]:

    model = get_embedding_model()

    embedding = model.encode(
        query,
        normalize_embeddings=True,
        convert_to_numpy=True
    )

    return embedding.tolist()


def build_job_chunks(
    title: str,
    company: str,
    description: str
) -> list[str]:

    model = get_embedding_model()

    tokenizer = model.tokenizer

    prefix_ids = tokenizer.encode(
        f"{title}. Company: {company}.",
        add_special_tokens=False
    )[:64]

    prefix = tokenizer.decode(
        prefix_ids,
        skip_special_tokens=True
    )

    description_ids = tokenizer.encode(
        description,
        add_special_tokens=False,
        truncation=False
    )

    chunk_size = (
        model.max_seq_length
        - len(prefix_ids)
        - tokenizer.num_special_tokens_to_add()
        - 8
    )

    overlap = 20

    if chunk_size <= overlap:
        raise ValueError("Invalid chunk size")

    step = chunk_size - overlap

    chunks = []

    if not description_ids:
        return [prefix]

    for start in range(
        0, len(description_ids), step
    ):

        chunk_ids = description_ids[
            start:start + chunk_size
        ]

        chunk_text = tokenizer.decode(
            chunk_ids,
            skip_special_tokens=True
        )

        chunks.append(
            f"{prefix} {chunk_text}"
        )

        if start + chunk_size >= len(description_ids):
            break

    return chunks


def encode_jobs(
    jobs: list[tuple[str, str, str]]
) -> list[list[float]]:

    if not jobs:
        return []

    model = get_embedding_model()

    all_chunks = []
    chunk_counts = []

    for title, company, description in jobs:

        chunks = build_job_chunks(
            title,
            company,
            description
        )

        all_chunks.extend(chunks)
        chunk_counts.append(len(chunks))

    chunk_embeddings = model.encode(
        all_chunks,
        batch_size=32,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=False
    )

    job_embeddings = []

    start = 0

    for count in chunk_counts:

        vectors = chunk_embeddings[
            start:start + count
        ]

        mean_vector = np.mean(
            vectors,
            axis=0
        )

        norm = np.linalg.norm(mean_vector)

        if not np.isfinite(norm) or norm == 0:
            raise ValueError("Invalid job embedding")

        normalized_vector = mean_vector / norm

        job_embeddings.append(
            normalized_vector.tolist()
        )

        start += count

    return job_embeddings