from collections import defaultdict


def reciprocal_rank_fusion(
    ranked_lists: list[list[int]],
    k: int = 60
) -> list[tuple[int, float]]:

    if k <= 0:
        raise ValueError(
            "RRF constant must be positive"
        )

    scores = defaultdict(float)

    for ranked_list in ranked_lists:

        seen = set()

        for rank, job_id in enumerate(
            ranked_list,
            start=1
        ):

            if job_id in seen:
                continue

            seen.add(job_id)

            scores[job_id] += (
                1.0 / (k + rank)
            )

    return sorted(
        scores.items(),
        key=lambda item: (
            -item[1],
            item[0]
        )
    )