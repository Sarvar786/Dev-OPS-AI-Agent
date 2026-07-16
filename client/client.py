import asyncio

from client.agent import Agent


def approve_tool(tool_name: str, arguments: dict) -> bool:
    print()
    print("Approval required")
    print(f"Tool: {tool_name}")
    print(f"Arguments: {arguments}")

    answer = input("Allow this push? Type 'yes' to continue: ")

    return answer.strip().lower() == "yes"


async def main():

    agent = Agent(approval_callback=approve_tool)

    await agent.connect()

    print("DevOps AI Assistant\n")

    try:
        while True:

            query = input("You : ")

            if query.lower() in {"exit", "quit"}:
                break

            answer = await agent.execute(query)

            print()

            print("Assistant:")

            print(answer)

            print()

    finally:
        await agent.close()


if __name__ == "__main__":
    asyncio.run(main())
