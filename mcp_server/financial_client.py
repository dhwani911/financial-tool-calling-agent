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

# Discover and Read MCP Resources
async def discover_resources(client):
	print("\nDiscovering MCP Resources....")
	
	resources_result = await client.list_resources()            # List out the available resources on the MCP server
	available_resources = resources_result.resources
	if not available_resources:
		print("No resources are available.")
		return
	
	print(f"\nDiscovered {len(available_resources)} resources:")
	
	for index, resource in enumerate(available_resources, start=1):
		print(f"\n{index}. Resource name: {resource.name}")
		print(f"URI: {resource.uri}")
		print(f"Description: {resource.description}")

	# Read the first discovered resource
	selected_resources = available_resources[0]
	
	print(f"\nReading resource: {selected_resources.name}")
	
	resource_result = await client.read_resource(selected_resources.uri)        # reads the resource content from the MCP server
	print("\nResource Content:")
	for content in resource_result.contents:                                # `resource_result.contents` contains the returned content.
		if hasattr(content, "text"):
			print(f"{content.text}")
			
			
# Discover and Retrieve MCP Prompts 
async def discover_prompts(client):
	print("\nDiscovering MCP Prompts....")
	
	prompts_result = await client.list_prompts()            # List out the available prompts on the MCP server
	available_prompts = prompts_result.prompts              # `prompts_result.prompts` provides their names and argument definitions.
	if not available_prompts:
		print("No prompts are available.")
		return
	
	print(f"\nDiscovered {len(available_prompts)} prompts:")
	
	for index, prompt in enumerate(available_prompts, start=1):
		print(f"\n{index}. Prompt name: {prompt.name}")
		print(f"Description: {prompt.description}")
		print(f"Arguments: {prompt.arguments}")
		
	# Read the first discovered prompt
	selected_prompt = available_prompts[0]
	
	print(f"\nSelected prompt: {selected_prompt.name}")

	# Provide arguments required by the prompt
	prompt_arguments = {
		"calculation_type": "ROI",
		"result": "25%",
		"inputs": "Investment: $10,000, Profit: $2,500"
	}
	
	print(f"\nRetriving Prompt....")

	prompt_result = await client.get_prompt(                    # `client.get_prompt` retrieves the selected prompt with the supplied arguments.
		selected_prompt.name,
		prompt_arguments
	)
	print("\nRetrieved Prompt Messages:")
	for message in prompt_result.messages:                      # `prompt_result.messages` contains the generated messages.
		print(f"\nRole: {message.role}")
		if hasattr(message.content, "text"):
			print(f"Content: {message.content.text}")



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

		# Discover and read MCP resources
		await discover_resources(client)

		# Discover and retrieve MCP prompts
		await discover_prompts(client)
				
		# Allow user to select and execute a tool
		#await execute_tool(client, available_tools)
		
if __name__ == "__main__":
	anyio.run(main)
	

