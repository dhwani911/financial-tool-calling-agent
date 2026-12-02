import anyio
import shutil
from pathlib import Path
from mcp import Client, StdioServerParameters

# Locate the project root directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Locate the MCP CLI installed in current virtual environment
MCP_CLI = shutil.which("mcp")
if MCP_CLI is None:
	raise RuntimeError("MCP CLI not found. Activate your virtual environment.")

# Configure the MCP server subprocess
server_params = StdioServerParameters(
	command=MCP_CLI, 
	args=["run", "mcp_server/financial_server.py",],
	cwd=str(PROJECT_ROOT),
)

async def execute_tool(client, tool_name, arguments):
	"""
	Execute a tool on the MCP server and print the result.

	Args:
		client (Client): The MCP client instance.
		tool_name (str): The name of the tool to execute.
		arguments (dict): A dictionary of arguments to pass to the tool.
	"""
	print(f"\nExecuting tool: {tool_name}")
	print(f"Arguments: {arguments}")
	
	# send tool call request to the MCP Server
	result = await client.call_tool(tool_name, arguments)
	
	# Check whether the server reported a tool error
	if result.is_error:
		print("Tool execution failed")		
		for block in result.content:
			if hasattr(block, "text"):
				print(f"Error: {block.text}")
		return 
	
	print("Tool execution succeeded")

	# Print structured output when available
	if result.structured_content is not None:
		print("Structured Output: ", result.structured_content)
		
	# Print text content returned by the server
	for block in result.content:
		if hasattr(block, "text"):
			print(f"Result: {block.text}")
	
	
async def main():
	print("Connecting to the Financial MCP Server...")
	
	async with Client(server_params) as client:
		print("\nConnected Successfully.")
		
		# Discover available tools
		result = await client.list_tools()
		
		print("\nAvailable Tools:")
		for tool in result.tools:
			print(f"\nTool name: {tool.name}")
		
		# Execute the ROI calculation tool
		await execute_tool(client, "calculate_roi", {"investment": 10000, "profit": 2500})
		
		# Execute the Profit calculation tool
		await execute_tool(client, "calculate_profit", {"revenue": 50000, "cost": 30000})
		
		# Execute the Compound Interest calculation tool
		await execute_tool(client, "calculate_compound_interest", {"principal": 10000, "annual_rate": 5, "years": 3})
		
		# Attempt to execute a non-existent tool to demonstrate error handling
		await execute_tool(
			client,
			"unknown_financial_tool",
			{}
		)
		
if __name__ == "__main__":
	anyio.run(main)
	

