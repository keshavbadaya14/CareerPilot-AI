from langchain_core.messages import (
    AIMessage,
    HumanMessage,
    ToolMessage
)

from langchain_core.tools import tool

from app.agents.graph import build_graph

from app.agents.tools import build_tools


@tool
def test_search_tool(
    query: str
) -> dict:
    """Return a synthetic job search result for testing."""

    return {
        "jobs": [
            {
                "id": 101,

                "title": "Python Intern",

                "company": "Test Company",

                "job_url": (
                    "https://example.com/jobs/101"
                )
            }
        ]
    }

test_search_tool.__test__ = False

class FakeToolModel:

    def bind_tools(
        self,
        tools
    ):

        return self

    def invoke(
        self,
        messages
    ):

        if isinstance(
            messages[-1],
            ToolMessage
        ):

            return AIMessage(

                content=(
                    "I found a Python Intern role."
                )
            )

        return AIMessage(

            content="",

            tool_calls=[

                {
                    "name": "test_search_tool",

                    "args": {

                        "query": "Python internship"
                    },

                    "id": "test-call-1",

                    "type": "tool_call"
                }
            ]
        )


class FakeDirectModel:

    def bind_tools(
        self,
        tools
    ):

        return self

    def invoke(
        self,
        messages
    ):

        return AIMessage(
            content="Hello, how can I help?"
        )


def test_agent_tool_execution():

    graph = build_graph(

        tools=[test_search_tool],

        model=FakeToolModel()
    )

    result = graph.invoke(

        {
            "messages": [

                HumanMessage(

                    content="Find Python internships."
                )
            ]
        },

        config={
            "recursion_limit": 10
        }
    )

    messages = result["messages"]

    assert any(

        isinstance(message, ToolMessage)

        for message in messages
    )

    assert "Python Intern" in (
        messages[-1].content
    )


def test_agent_direct_response():

    graph = build_graph(

        tools=[test_search_tool],

        model=FakeDirectModel()
    )

    result = graph.invoke({

        "messages": [

            HumanMessage(content="Hello")
        ]
    })

    assert not any(

        isinstance(message, ToolMessage)

        for message in result["messages"]
    )


def test_agent_tools_registered():

    tools = build_tools(
        user_id=1
    )

    names = {
        item.name
        for item in tools
    }

    assert names == {

        "search_jobs",

        "recommend_jobs",

        "get_candidate_profile",

        "get_job_details",

        "analyse_skill_gap",

        "compare_jobs"
    }


def test_tools_do_not_accept_user_id():

    tools = build_tools(
        user_id=1
    )

    for item in tools:

        assert "user_id" not in item.args