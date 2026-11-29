import httpx


BASE_URL = (
    "http://127.0.0.1:8000/api/v1/jobs/search"
)


queries = [

    "Python backend developer",

    "Artificial intelligence engineer",

    "Software engineer with cloud experience"

]


modes = [
    "keyword",
    "semantic",
    "hybrid"
]


with httpx.Client(timeout=120.0) as client:

    # Warm up the embedding model.
    warmup = client.get(
        BASE_URL,
        params={
            "q": "Software engineer",
            "mode": "semantic",
            "limit": 1
        }
    )

    warmup.raise_for_status()

    for query in queries:

        print("\n" + "=" * 60)

        print("QUERY:", query)

        for mode in modes:

            response = client.get(
                BASE_URL,
                params={
                    "q": query,
                    "mode": mode,
                    "limit": 5
                }
            )

            response.raise_for_status()

            data = response.json()

            print(f"\nMODE: {mode.upper()}")

            print(
                "Latency:",
                data["latency_ms"],
                "ms"
            )

            for result in data["results"]:

                job = result["job"]

                print(
                    f"{result['rank']}. "
                    f"{job['title']} "
                    f"- {job['company']}"
                )