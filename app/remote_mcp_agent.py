from openai import OpenAI, OpenAIError
from app.openai_client import create_openai_client, get_openai_model

REMOTE_MCP_SERVER_URL = "https://developers.openai.com/mcp"

def create_remote_mcp_response(client: OpenAI, model: str, question: str):
	"""
	Send a question to OpenAI using a remote MCP server.
	"""
	
	response = client.responses.create(
		model=model,
		tools=[
			{
				"type": "mcp",                                      # Tells OpenAI to use MCP Server's Tools
				"server_label": "openai_docs",                      # Identifies the remote server
				"server_description": (
					"Search and read public OpenAI documentation."
				),
				"server_url": REMOTE_MCP_SERVER_URL,                # specifies the remote endpoints
				"require_approval": "never"
			}
		],
		input=question,
	)
	
	return response

def main():
	print("Initializing OpenAI client...")
	
	try:
		client = create_openai_client()
		model = get_openai_model()

		print(f"Using model: {model}")
		print("Connecting to remote MCP server...")

		question = (
			"Search the OpenAI documentation for the Responses API "
			"and explain how function calling works."
		)
		
		response = create_remote_mcp_response(client, model, question)
		print("\nRemote MCP response received!")
		
		print("\nResponse:")
		print(response.output_text)

		print("\nResponse ID:")
		print(response.id)
	
		print("\nOutput item types:")
		
		for item in response.output:
			print(item.type)
		
	except OpenAIError as error:
		print(f"\nOpenAI API error: {error}")
		
	except Exception as error:
		print(f"\nUnexpected error: {error}")
		
		
if __name__ == "__main__":
	main()
