import json
from xml.etree.ElementTree import indent

import anyio
import shutil

from pathlib import Path
from mcp import Client, StdioServerParameters

# Reuse existing OpenAI Configuration to connect OpenAI Agent to MCP Client and finacial assistant system instructions
from app.openai_client import create_openai_client, get_openai_model
from app.agent import SYSTEM_INSTRUCTIONS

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

# Send Financial Question to OpenAI with MCP Tools(OpenAI Tool Definitions)
def send_question_to_openai(question, openai_tools):
	if not isinstance(question, str) or not question.strip():
		raise ValueError("Question must be a non-empty string.")
	
	# Initializing existing OpenAI client
	open_ai_client = create_openai_client()
	
	# Retrive configuration model
	model = get_openai_model()

	print("\nSending financial question to OpenAI...")
	
	response = open_ai_client.responses.create(model=model, input=question.strip(), tools=openai_tools, instructions=SYSTEM_INSTRUCTIONS, tool_choice="auto")
	
	return response


# Inspect OpenAI Function Calls
def inspect_openai_response(response):
	function_calls = [item for item in response.output if item.type == "function_call"] 
	
	if not function_calls:
		print("\nOpenAI did not request any tool calls.")
		print("\nResponse:")
		print(response.output_text)
		return

	print("\nOpenAI requested tool call(s)!")
	
	for function_call in function_calls:
		print("\nTool name:", function_call.name)
		
		arguments = json.loads(function_call.arguments)
		print("\nArguments:", json.dumps(arguments,indent=4))


# Connection of MCP + OpenAI Agent to answer financial questions
async def main():
	print("Connecting to MCP Server...")

	async with Client(server_params) as mcp_client:
		print("Connected Successfully")

		# Discover MCP Tools
		tools_result = await mcp_client.list_tools()
		mcp_tools = tools_result.tools
		print(f"\nDiscovered {len(mcp_tools)} tools:")
	    
		# Convert MCP Tools to OpenAI Tool Definitions
		openai_tools = convert_mcp_tools_to_openai_tools(mcp_tools)
		print("\nOpenAI Compatible Tool Definitions:\n")

		print("\nOpenAI-compatible tools prepared.")
		
		# Accept user question 
		question = input("\nPlease enter your financial question: ")
		
		# Send question and tools to OpenAI
		response = send_question_to_openai(question, openai_tools)
		
		# Inspect the requested openai function call
		inspect_openai_response(response)
			
if __name__ == "__main__":
	anyio.run(main)
