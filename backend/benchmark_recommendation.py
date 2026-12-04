import httpx


BASE_URL = "http://127.0.0.1:8000/api/v1"

USER_ID = 1

QUERY = "AI engineer Python backend developer"


with httpx.Client(
    timeout=300.0,
    trust_env=False
) as client:

    search_response = client.get(

        f"{BASE_URL}/jobs/search",

        params={

            "q": QUERY,

            "mode": "hybrid",

            "limit": 10
        }
    )

    search_response.raise_for_status()

    recommendation_response = client.post(

        f"{BASE_URL}/recommendations/{USER_ID}",

        json={

            "query": QUERY,

            "limit": 10,

            "filters": {},

            "strict_experience": True
        }
    )

    recommendation_response.raise_for_status()

    search_data = search_response.json()

    recommendation_data = (
        recommendation_response.json()
    )

    print("\n" + "=" * 60)

    print("HYBRID SEARCH RESULTS")

    print("=" * 60)

    for hit in search_data["results"]:

        job = hit["job"]

        print(

            f"{hit['rank']}. "

            f"{job['title']} - "

            f"{job['company']}"
        )

    print("\n" + "=" * 60)

    print("PERSONALIZED RECOMMENDATIONS")

    print("=" * 60)

    for hit in (
        recommendation_data["recommendations"]
    ):

        job = hit["job"]

        print(

            f"\n{hit['rank']}. "

            f"{job['title']} - "

            f"{job['company']}"
        )

        print(
            "Match score:",
            hit["match_score"]
        )

        print(
            "Matched skills:",
            hit["matched_skills"]
        )

        print(
            "Potential gaps:",
            hit["missing_skills"]
        )

        print("Extraction:", hit["skill_source"])

        print(
            "Missing requirement groups:",
            hit["missing_requirement_groups"]
        )

        print(
            "Optional skill gaps:",
            hit["missing_optional_skills"]
        )

        print(
            "Other alternatives:",
            hit["other_alternatives"]
        )

        print(
            "Unclassified skill gaps:",
            hit["other_missing_skills"]
        )

    print(

        "\nRecommendation latency:",

        recommendation_data["latency_ms"],

        "ms"
    )