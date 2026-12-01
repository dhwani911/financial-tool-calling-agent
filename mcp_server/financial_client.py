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

async def main():
	print("Connecting to the Financial MCP Server...")
	
	async with Client(server_params) as client:
		print("\nConnected Successfully.")
		
		# Discover available tools
		result = await client.list_tools()
		
		print("\nAvailable Tools:")
		for tool in result.tools:
			print(f"\nTool name: {tool.name}")
			print(f"Description: {tool.description}")
			print(f"Input Schema:")
			print(tool.input_schema)
			
if __name__ == "__main__":
	anyio.run(main)
	

