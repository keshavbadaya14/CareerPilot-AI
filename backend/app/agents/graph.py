import json

from threading import Lock

from uuid import uuid4

from langchain_core.messages import (
    HumanMessage,
    SystemMessage,
    ToolMessage
)

from langchain_google_genai import (
    ChatGoogleGenerativeAI
)

from langgraph.graph import (
    StateGraph,
    MessagesState,
    START,
    END
)

from langgraph.prebuilt import (
    ToolNode,
    tools_condition
)

from langgraph.checkpoint.memory import (
    InMemorySaver
)

from app.core.config import settings

from app.agents.tools import build_tools

from app.agents.prompts import SYSTEM_PROMPT


# Temporary short-term conversational memory.
checkpointer = InMemorySaver()

# Prevent concurrent requests from modifying the
# same conversation state simultaneously.
thread_locks = [
    Lock() for _ in range(32)
]


def create_model():

    if not settings.GEMINI_API_KEY:

        raise ValueError(
            "Gemini API key is not configured"
        )

    return ChatGoogleGenerativeAI(

        model=settings.GEMINI_MODEL,

        api_key=settings.GEMINI_API_KEY,

        vertexai=False,

        temperature=0.1,

        timeout=60,

        max_retries=2
    )


def build_graph(
    tools,
    model,
    saver=None
):

    model_with_tools = model.bind_tools(
        tools
    )

    def call_model(
        state: MessagesState
    ):

        messages = [

            SystemMessage(
                content=SYSTEM_PROMPT
            ),

            *state["messages"]
        ]

        response = model_with_tools.invoke(
            messages
        )

        if response.tool_calls:

            for call in response.tool_calls:

                print(
                    f"[AGENT TOOL] {call['name']} | "
                    f"Arguments: {call['args']}",
                    flush=True
                )

        else:

            print(
                "[AGENT] Final answer generated",
                flush=True
            )
            
        return {
            "messages": [response]
        }

    graph = StateGraph(
        MessagesState
    )

    graph.add_node(
        "agent",
        call_model
    )

    graph.add_node(

        "tools",

        ToolNode(

            tools,

            handle_tool_errors=(
                "Tool execution failed. "
                "Do not invent a result."
            )
        )
    )

    graph.add_edge(
        START,
        "agent"
    )

    graph.add_conditional_edges(

        "agent",

        tools_condition,

        {
            "tools": "tools",

            END: END
        }
    )

    graph.add_edge(
        "tools",
        "agent"
    )

    return graph.compile(
        checkpointer=saver
    )


def get_answer_text(
    message
) -> str:

    content = message.content

    if isinstance(content, str):
        return content

    parts = []

    for block in content:

        if isinstance(block, str):

            parts.append(block)

        elif (
            isinstance(block, dict)

            and block.get("type") == "text"

            and not block.get("thought")
        ):

            parts.append(
                block.get("text", "")
            )

    return "\n".join(parts)


def run_agent(
    user_id: int,
    message: str,
    thread_id: str | None = None
) -> dict:

    thread_id = thread_id or str(
        uuid4()
    )

    internal_thread_id = (
        f"user:{user_id}:{thread_id}"
    )

    human_message_id = str(
        uuid4()
    )

    graph = build_graph(

        tools=build_tools(user_id),

        model=create_model(),

        saver=checkpointer
    )

    config = {

        "configurable": {

            "thread_id": internal_thread_id
        },

        "recursion_limit": 25
    }

    lock = thread_locks[
        hash(internal_thread_id)
        % len(thread_locks)
    ]

    with lock:

        result = graph.invoke(

            {
                "messages": [

                    HumanMessage(

                        content=message,

                        id=human_message_id
                    )
                ]
            },

            config=config
        )

    messages = result["messages"]

    answer = get_answer_text(
        messages[-1]
    )

    if not answer.strip():

        raise RuntimeError(
            "Agent returned an empty answer"
        )

    # Collect only tool results generated during
    # the current user turn.
    current_turn = False

    tool_trace = []
    sources = {}

    for item in messages:

        if item.id == human_message_id:

            current_turn = True
            continue

        if not current_turn:
            continue

        if not isinstance(item, ToolMessage):
            continue

        tool_name = item.name or "unknown"

        status = getattr(
            item,
            "status",
            "success"
        )

        try:

            data = json.loads(
                item.content
            )

        except (TypeError, ValueError):

            data = {}

        if isinstance(data, dict):

            if data.get("error"):
                status = "error"

            for job in data.get("jobs", []):

                if not isinstance(job, dict):
                    continue

                required_fields = {

                    "id",

                    "title",

                    "company",

                    "job_url"
                }

                if required_fields <= job.keys():

                    sources[job["id"]] = {

                        "id": job["id"],

                        "title": job["title"],

                        "company": job["company"],

                        "job_url": job["job_url"]
                    }

        tool_trace.append({

            "tool_name": tool_name,

            "status": status
        })

    return {

        "thread_id": thread_id,

        "answer": answer,

        "tools_used": tool_trace,

        "sources": list(
            sources.values()
        )
    }