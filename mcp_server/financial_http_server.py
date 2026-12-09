import anyio

from mcp_server.financial_server import mcp


async def main():
    """
    Start the Financial MCP Server using Streamable HTTP.
    """

    print("Starting Financial MCP HTTP Server...")
    print("MCP endpoint: http://127.0.0.1:8000/mcp")

    await mcp.run_streamable_http_async(
        host="127.0.0.1",
        port=8000,
        streamable_http_path="/mcp",
        json_response=True,
        stateless_http=True,
    )


if __name__ == "__main__":
    anyio.run(main)