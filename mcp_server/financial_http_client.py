import anyio
import httpx2

from mcp import Client
from mcp.client.streamable_http import streamable_http_client

from app.oauth_client import (
	login_with_browser,
	exchange_authorization_code,
)

MCP_SERVER_URL = "http://127.0.0.1:8000/mcp"


async def main():
	print("Starting Auth0 authentication...")

	# Step 1: Authenticate with Auth0.
	authorization = login_with_browser()
	tokens = exchange_authorization_code(authorization)

	access_token = tokens.access_token

	print("Auth0 authentication successful!")
	print("Access token received:", bool(access_token))

	# Step 2: Configure HTTP authentication.
	headers = {
		"Authorization": f"Bearer {access_token}"
	}

	async with httpx2.AsyncClient(headers=headers) as http_client:

		# Step 3: Connect to the authenticated MCP server.
		print("\nConnecting to Financial MCP HTTP Server...")

		async with Client(
				streamable_http_client(
					MCP_SERVER_URL,
					http_client=http_client,
				)
		) as client:

			print("Connected successfully!\n")

			# Step 4: Discover available MCP tools.
			result = await client.list_tools()

			print("Discovered MCP Tools:")

			for tool in result.tools:
				print(f"- {tool.name}: {tool.description}")

			# Step 5: Execute calculate_profit.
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
