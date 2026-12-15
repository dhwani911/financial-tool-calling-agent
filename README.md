# Financial Tool-Calling Agent

A Python-based AI agent that uses OpenAI and the Model Context Protocol (MCP) to discover and execute financial calculation tools dynamically.

This project demonstrates agentic workflows, MCP client-server communication, Tool discovery, sequential Tool Calling, input validation, error handling, and OAuth 2.0 authentication.

## Project Overview

The Financial Tool-Calling Agent allows users to ask financial questions in natural language. The AI agent determines which financial tools are needed, discovers the available tools through an MCP server, executes them, and generates a response based on the returned results.

For example:

**User question:**

"Calculate my profit if revenue is $50,000 and cost is $30,000, and then calculate ROI on an investment of $10,000."

The agent:

1. Discovers the available financial tools.
2. Calls `calculate_profit`.
3. Uses the returned profit to call `calculate_roi`.
4. Generates a final response using the tool results.

## Architecture

```text
                  User
                    |
                    v
             Natural Language
                    |
                    v
              OpenAI Agent
                    |
                    v
                MCP Client
                    |
             Tool Discovery
                    |
                    v
            Financial MCP Server
                    |
          +---------+----------+
          |         |          |
          v         v          v
       ROI Tool  Profit Tool  Compound
                              Interest
          |         |          |
          +---------+----------+
                    |
                    v
             Validated Results
                    |
                    v
              OpenAI Agent
                    |
                    v
               Final Answer
```

## Key Features

### 1. Financial Calculation Tools

The MCP server exposes three financial tools:

| Tool | Description |
|---|---|
| `calculate_roi` | Calculates Return on Investment |
| `calculate_profit` | Calculates profit from revenue and cost |
| `calculate_compound_interest` | Calculates compound interest |

Pydantic schemas validate tool inputs and help prevent invalid calculations.

### 2. Model Context Protocol (MCP)

Implemented MCP capabilities include:

- MCP server and client architecture.
- STDIO transport.
- Streamable HTTP transport.
- Dynamic tool discovery.
- Tool execution through MCP.
- MCP resources.
- MCP prompts.
- OpenAI Responses API integration.
- Sequential tool execution.
- Error handling and reliability.

### 3. OpenAI Integration

The project integrates OpenAI Responses API with MCP.

The agent:

- Discovers MCP tools dynamically.
- Converts discovered tools into OpenAI-compatible tool definitions.
- Allows the model to select appropriate tools.
- Executes requested tools through the MCP client.
- Returns tool results to the model.
- Supports sequential tool execution.

### 4. OAuth 2.0 Authentication

Auth0 is used to authenticate users connecting to the Financial MCP HTTP server.

Implemented security capabilities:

- OAuth 2.0 Authorization Code Flow with PKCE.
- Auth0 browser-based authentication.
- JWT access token verification.
- JWKS-based signature verification.
- Issuer and audience validation.
- Bearer token authentication for HTTP requests.

**Note:** Fine-grained permission-based authorization is not yet implemented.

## Technology Stack

- Python 3.13
- OpenAI Responses API
- Model Context Protocol (MCP)
- FastMCP / MCP Python SDK
- Pydantic
- Auth0
- OAuth 2.0 and JWT
- AnyIO
- Pytest

## Project Structure

```text
financial-tool-calling-agent/
│
├── app/
│   ├── agent.py
│   ├── tools.py
│   ├── schemas.py
│   ├── openai_client.py
│   ├── tool_definitions.py
│   ├── mcp_agent.py
│   ├── remote_mcp_agent.py
│   ├── oauth_client.py
│   └── auth0_token_verifier.py
│
├── mcp_server/
│   ├── financial_server.py
│   ├── financial_client.py
│   ├── financial_http_server.py
│   └── financial_http_client.py
│
├── tests/
│   ├── test_mcp_agent.py
│   ├── test_oauth_client.py
│   └── test_oauth_refresh.py
│
├── .env.example
├── .gitignore
├── pytest.ini
└── README.md
```

## Getting Started

### 1. Clone the repository

```bash
git clone <your-github-repository-url>
cd financial-tool-calling-agent
```

### 2. Create a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

If your repository contains a requirements file:

```bash
pip install -r requirements.txt
```

Otherwise, install the dependencies listed in your project configuration.

### 4. Configure environment variables

Create a `.env` file in the project root.

Configure the following variables:

```env
OPENAI_API_KEY=
OPENAI_MODEL=

AUTH0_DOMAIN=
AUTH0_CLIENT_ID=
AUTH0_AUDIENCE=https://financial-agent-mcp
AUTH0_REDIRECT_URI=http://localhost:8765/callback
AUTH0_SCOPE=openid profile offline_access tools:read tools:execute
```

Configure your Auth0 application with the appropriate callback URL and API permissions.

**Security:** Never commit `.env` or expose API keys, OAuth tokens, or client secrets.

### 5. Run the MCP STDIO server/client

Use the STDIO client entry point implemented in the repository:

```bash
python -m mcp_server.financial_client
```

### 6. Run the MCP HTTP server

Terminal 1:

```bash
python -m mcp_server.financial_http_server
```

The local MCP endpoint is:

```text
http://127.0.0.1:8000/mcp
```

Terminal 2:

```bash
python -m mcp_server.financial_http_client
```

The HTTP client authenticates through Auth0 before connecting to the MCP server.

### 7. Run tests

```bash
pytest -v
```

## Example Financial Calculations

### Profit

Input:

- Revenue: $50,000
- Cost: $30,000

Output:

```text
Profit: $20,000
```

### Return on Investment

Input:

- Investment: $10,000
- Profit: $20,000

Output:

```text
ROI: 200%
```

## Learning Outcomes

This project was developed to gain practical experience with:

- Building AI agents using Python.
- Integrating LLMs with external tools.
- Understanding MCP client-server architecture.
- Implementing dynamic tool discovery.
- Building sequential tool-calling workflows.
- Validating AI-generated tool inputs.
- Handling tool execution failures.
- Securing MCP communication using OAuth 2.0.
- Testing AI and MCP integrations.

## Future Improvements

- Fine-grained MCP authorization.
- Additional external MCP server integrations.
- Human-in-the-loop approval workflows.
- Improved observability and tracing.
- Stateful agent orchestration.
- Agent workflow evaluation and monitoring.

## Disclaimer

This project is intended for educational and demonstration purposes. Financial calculations are illustrative and should not be treated as professional financial advice.