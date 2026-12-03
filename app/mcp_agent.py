import anyio
import shutil

from pathlib import Path
from mcp import Client, StdioServerParameters

# Configure MCP Server
PROJECT_ROOT = Path(__file__).resolve().parent.parent
MCP_CLI = shutil.which("mcp")
if MCP_CLI is None:
	raise RuntimeError("MCP CLI not found. Activate your virtual environment.")

server_params = StdioServerParameters(
	command=MCP_CLI, 
	args=["run", "mcp_server/financial_server.py",],
	cwd=str(PROJECT_ROOT))

# Convert MCP Tool Definitions into OpenAI Tool Definitions
def convert_mcp_tools_to_openai_tools(mcp_tools):
	openai_tools = []
	for mcp_tool in mcp_tools:
		openai_tool = {
			"type": "function",
			"name": mcp_tool.name,
			"description": mcp_tool.description or "",
			"parameters": mcp_tool.input_schema,
		}
		openai_tools.append(openai_tool)
	return openai_tools

async def main():
	print("Connecting to MCP Server...")
    
	async with Client(server_params) as client:
		print("Connected Successfully")
	    
		# Discover MCP Tools
		tools_result = await client.list_tools()
		mcp_tools = tools_result.tools
		print("\nDiscovered {len(mcp_tools)} tools:")
	    
		# Convert MCP Tools to OpenAI Tool Definitions
		openai_tools = convert_mcp_tools_to_openai_tools(mcp_tools)
		print("\nOpenAI Compatible Tool Definitions:\n")
		
		for tool in openai_tools:
			print(tool)

			
if __name__ == "__main__":
	anyio.run(main)

