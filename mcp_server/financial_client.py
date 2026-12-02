import anyio
import shutil
from pathlib import Path
from mcp import Client, StdioServerParameters
from pydantic import json
import json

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


# Discover available Tools
async def discover_tools(client):
	print("\n Discover available tools on the MCP Server...")
	
	tool_result = await client.list_tools()
	
	available_tools = tool_result.tools
	
	print(f"Discovered {len(available_tools)} tools:")
	
	for index, tool in enumerate(available_tools, start=1):
		print(f"{index}. Tool name: {tool.name}")
		print(f"   Description: {tool.description}")
		print(f"Input Schema: {tool.input_schema}")
	return available_tools


async def execute_tool(client, available_tools):
	"""
	Execute a tool on the MCP server and print the result.

	Args:
		client (Client): The MCP client instance.
		tool_name (str): The name of the tool to execute.
		arguments (dict): A dictionary of arguments to pass to the tool.
	"""
	print("\nSelect a tool to execute:")
	
	for index, tool in enumerate(available_tools, start=1):
		print(f"{index}. {tool.name}")
		
	try:
		selection = int(input("Enter the Tool number: "))
		
		if selection < 1 or selection > len(available_tools):
			print("Invalid tool selection")
			return 
		
		selected_tool = available_tools[selection - 1]	
	
		print(f"\nSelected tool: {selected_tool.name}")
	
		print("\nInput Schema:")
		print(json.dumps(selected_tool.input_schema, indent=4))
		
		raw_arguments = input("\nEnter the Tool arguments as a JSON string: ")
		arguments = json.loads(raw_arguments)
		if not isinstance(arguments, dict):
			print("Arguments must be a JSON object.")
			return

		print(f"\nExecuting: {selected_tool.name}")
		print(f"Arguments: {arguments}")

		# Call the dynamically selected MCP tool
		result = await client.call_tool(selected_tool.name, arguments)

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

	except ValueError:
		print("Invalid selection or JSON input.")

	except Exception as exc:
		print(f"Unexpected error: {exc}")
	
	
async def main():
	print("Connecting to the Financial MCP Server...")
	
	async with Client(server_params) as client:
		print("\nConnected Successfully.")

		# Discover available tools
		available_tools = await discover_tools(client)
		
		if not available_tools:
			print("No tools are available.")
			return
		
		# Allow user to select and execute a tool
		await execute_tool(client, available_tools)
		
if __name__ == "__main__":
	anyio.run(main)
	

