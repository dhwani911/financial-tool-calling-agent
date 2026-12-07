import anyio
import json
from types import SimpleNamespace

from app.mcp_agent import execute_mcp_tool

# Mock MCP Response
class MockResult:
	def __init__(self, structured_content=None, content=None, is_error=False):
		self.structured_content = structured_content
		self.content = content or []
		self.is_error = is_error


# Mock MCP Client
class MockMCPClient:
	def __init__(self, result=None, exception=None):
		self.result = result
		self.exception = exception
		self.called_tool = None
		self.called_arguments = None
		
	async def call_tool(self, tool_name, arguments):
		self.called_tool = tool_name
		self.called_arguments = arguments
		if self.exception:
			raise self.exception
		return self.result

# Mock OpenAI function call
def create_function_call(tool_name, arguments):
	return SimpleNamespace(
		name=tool_name,
		arguments=arguments
	)

# Test 1: Successful MCP execution
def test_successful_mcp_tool_execution():

	async def run_test():

		mock_client = MockMCPClient(
			result=MockResult(
				structured_content={"result": 20000.0}
			)
		)

		function_call = create_function_call(
			"calculate_profit",
			'{"revenue": 50000, "cost": 30000}'
		)

		result = await execute_mcp_tool(
			mock_client,
			function_call,
			{"calculate_profit"}
		)

		assert result == {"result": 20000.0}

		assert mock_client.called_tool == "calculate_profit"

		assert mock_client.called_arguments == {
			"revenue": 50000,
			"cost": 30000
		}

	anyio.run(run_test)
	

# Test 2: Invalid JSON arguments
def test_invalid_json_arguments():
	async def run_test():

		mock_client = MockMCPClient()

		function_call = create_function_call(
			"calculate_profit",
			'{"revenue": 50000,'
		)

		result = await execute_mcp_tool(
			mock_client,
			function_call,
			{"calculate_profit"}
		)

		assert result == {
			"error": "Invalid JSON arguments."
		}

		# MCP should not be called.
		assert mock_client.called_tool is None

	anyio.run(run_test)
	

# Test 3: Unknown MCP tool
def test_unknown_mcp_tool():

    async def run_test():

        mock_client = MockMCPClient()

        function_call = create_function_call(
            "calculate_tax",
            '{}'
        )

        result = await execute_mcp_tool(
            mock_client,
            function_call,
            {
                "calculate_profit",
                "calculate_roi"
            }
        )

        assert result == {
            "error": "Tool 'calculate_tax' is not available."
        }

        # Unknown tools must not execute.
        assert mock_client.called_tool is None

    anyio.run(run_test)


# Test 4: MCP execution failure
def test_mcp_execution_failure():

    async def run_test():

        mock_client = MockMCPClient(
            result=MockResult(
                is_error=True
            )
        )

        function_call = create_function_call(
            "calculate_profit",
            '{"revenue": 50000, "cost": 30000}'
        )

        result = await execute_mcp_tool(
            mock_client,
            function_call,
            {"calculate_profit"}
        )

        assert result == {
            "error": "Tool 'calculate_profit' execution failed."
        }

    anyio.run(run_test)


# Test 5: Unexpected MCP exception
def test_unexpected_mcp_exception():

    async def run_test():

        mock_client = MockMCPClient(
            exception=RuntimeError("Connection lost")
        )

        function_call = create_function_call(
            "calculate_profit",
            '{"revenue": 50000, "cost": 30000}'
        )

        result = await execute_mcp_tool(
            mock_client,
            function_call,
            {"calculate_profit"}
        )

        assert result == {
            "error": "Unexpected MCP tool execution failure."
        }

    anyio.run(run_test)