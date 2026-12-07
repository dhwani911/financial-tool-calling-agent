import json
from xml.etree.ElementTree import indent

import anyio
import shutil

from pathlib import Path

from click import argument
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

async def execute_mcp_tool(mcp_client, function_call):
	"""
	Execute MCP Tool requested by OpenAI.
	"""
	tool_name = function_call.name
	
	# Convert OpenAI'S json arguments to Python dictionary
	arguments = json.loads(function_call.arguments)

	print(f"\nExecuting MCP tool: {tool_name}")
	print("\nTool arguments:")
	print(json.dumps(arguments, indent=4))

	# Execute the requested tool through the MCP client.
	result = await mcp_client.call_tool(tool_name, arguments)           # call_tool() executes selected tool on the MCPServer.
	
	# Check whether MCP reported an execution error
	if result.is_error:
		print("\nMCP tool execution failed.")
		return {
			"error": "MCP tool execution failed."
		}
	
	# Prefer structured output when available
	if result.structured_content is not None:
		tool_result = result.structured_content                         # `structured_content` is a structured representation of the tool's output, if available.
	else:
		# Otherwise, extract text from the MCP response.
		tool_result = [
			content.text
			for content in result.content
			if hasattr(content, "text")
		]

	print("\nMCP tool result:")
	print(json.dumps(tool_result, indent=4, default=str))
	
	return tool_result


async def execute_function_calls(mcp_client, response):
	"""
	Execute all function calls requested by OpenAI.
	"""
	tool_outputs = []
	
	for function_call in response.output:
		if function_call.type != "function_call":
			continue    
		
		# Execute the requested MCP Tool and collect the output
		tool_result = await execute_mcp_tool(mcp_client, function_call)

		# Prepare the result in OpenAI Responses API format.
		tool_output = {"type": "function_call_output", "call_id": function_call.call_id, "output": json.dumps(tool_result, default=str)}
		tool_outputs.append(tool_output)
		
	return tool_outputs
		

async def send_tool_outputs_to_openai(previous_response_id, tool_outputs, openai_tools):
	"""
	Send the outputs of executed tools back to OpenAI for further processing.
	"""
	openai_client = create_openai_client()
	model = get_openai_model()

	print("\nSending MCP tool outputs back to OpenAI...")
	
	response = openai_client.responses.create(
		model=model,
		input=tool_outputs,  
		tools=openai_tools,
		previous_response_id=previous_response_id,  # Reference the previous response
		instructions=SYSTEM_INSTRUCTIONS,
		tool_choice="auto",		
	)
	
	return response

def clean_response(text):
	"""
    Remove Markdown formatting from the final response.
    """
	text = text.replace("**", "")
	text = text.replace("__", "")
	return text

# Connection of MCP + OpenAI Agent to answer financial questions
async def main():
	print("Connecting to MCP Server...")

	async with Client(server_params) as mcp_client:
		print("Connected Successfully")

		# 1. Discover MCP Tools
		tools_result = await mcp_client.list_tools()
		mcp_tools = tools_result.tools
		print(f"\nDiscovered {len(mcp_tools)} tools:")
	    
		# 2. Convert MCP Tools to OpenAI Tool Definitions
		openai_tools = convert_mcp_tools_to_openai_tools(mcp_tools)
		print("\nOpenAI Compatible Tool Definitions:\n")

		print("\nOpenAI-compatible tools prepared.")
		
		# 3. Accept user question 
		question = input("\nPlease enter your financial question: ")
		
		# 4. Send question and tools to OpenAI
		response = send_question_to_openai(question, openai_tools)

		# 5. Continue tool execution until OpenAI does not request any more tool calls
		max_iterations = 5
		
		for iteration in range(max_iterations):
			print(f"\nOrchestration round: {iteration + 1}")
			
			# Check whether Openai requested any tool calls
			function_calls = [item for item in response.output if item.type == "function_call"]
			
			# No more tool calls: display final response and exit
			if not function_calls:
				print("\nFinal Response:")
				print(clean_response(response.output_text))
				return
			
			# Execute requested MCP tools.
			tool_outputs = await execute_function_calls(mcp_client, response)
			
			# Send result back to OpenAI for further processing
			response = await send_tool_outputs_to_openai(response.id, tool_outputs, openai_tools)

		print("\nMaximum orchestration iterations reached.")	

			
if __name__ == "__main__":
	anyio.run(main)
