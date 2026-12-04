import httpx


BASE_URL = (
    "http://127.0.0.1:8000/api/v1"
)

USER_ID = 1

thread_id = None


print("=" * 60)

print("CAREERPILOT AI - CAREER ASSISTANT")

print("Type 'exit' to quit.")

print("Type 'new' to start a new conversation.")

print("=" * 60)


with httpx.Client(
    timeout=300.0,
    trust_env=False
) as client:

    while True:

        message = input(
            "\nYou: "
        ).strip()

        if message.lower() == "exit":
            break

        if message.lower() == "new":

            thread_id = None

            print(
                "New conversation started."
            )

            continue

        if not message:
            continue

        try:

            response = client.post(

                f"{BASE_URL}/chat/{USER_ID}",

                json={

                    "message": message,

                    "thread_id": thread_id
                }
            )

            response.raise_for_status()

            data = response.json()

            thread_id = data["thread_id"]

            print(
                "\nCareerPilot AI:"
            )

            print(
                data["answer"]
            )

            print(
                "\nTools used:"
            )

            for item in data["tools_used"]:

                print(

                    f" - {item['tool_name']}"

                    f" ({item['status']})"
                )

            if data["sources"]:

                print("\nJob sources:")

                for job in data["sources"]:

                    print(

                        f" - [{job['id']}] "

                        f"{job['title']} "

                        f"- {job['company']}"
                    )

                    print(
                        f"   {job['job_url']}"
                    )

        except httpx.HTTPError as exc:

            print(
                "Request failed:",
                exc
            )