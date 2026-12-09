import anyio
from mcp import Client

MCP_SERVER_URL = "http://127.0.0.1:8000/mcp"


async def main():
    print("Connecting to Financial MCP HTTP Server...")

    async with Client(MCP_SERVER_URL) as client:
        print("Connected successfully!\n")

        # Discover tools exposed by the MCP server
        result = await client.list_tools()

        print("Discovered MCP Tools:")

        for tool in result.tools:
            print(f"- {tool.name}: {tool.description}")

        # Execute the calculate_profit tool
        print("\nExecuting calculate_profit...")

        result = await client.call_tool(
            "calculate_profit",
            {
                "revenue": 50000,
                "cost": 30000,
            },
        )

        if result.is_error:
            print("Tool execution failed.")
            print(result.content)
            return

        print("\nTool execution successful!")

        print("Structured result:")
        print(result.structured_content)

        if result.content:
            print("\nContent:")
            for item in result.content:
                if hasattr(item, "text"):
                    print(item.text)


if __name__ == "__main__":
    anyio.run(main)