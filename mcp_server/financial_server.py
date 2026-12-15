import sys
from pathlib import Path

# Add the project root to Python's import path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from mcp.server import MCPServer
from mcp.server.auth.settings import AuthSettings
from app.auth0_token_verifier import Auth0TokenVerifier
from app.oauth_client import get_auth0_configuration
from app.tools import calculate_roi as calculate_roi_function, calculate_profit as calculate_profit_function, \
	calculate_compound_interest as calculate_compound_interest_function

# Load Auth0 configuration
auth0_config = get_auth0_configuration()

# Configure MCP authentication settings
auth_settings = AuthSettings(issuer_url=f"https://{auth0_config['domain'].removeprefix('https://').rstrip('/')}/",
                             resource_server_url="http://127.0.0.1:8000", validate_token_resource=False)

# Create an instance of the MCPServer
mcp = MCPServer(name="Financial MCP Server", token_verifier=Auth0TokenVerifier(), auth=auth_settings)


# Expose the existing ROI calculation function as an MCP tool
# Tool 1
@mcp.tool()
def calculate_roi(investment: float, profit: float) -> float:
	"""Calculate Return on Investment (ROI).
	
    Args:
    investment: The original amount invested.
    profit: The profit earned from the investment.

    Returns:
        ROI percentage.
	"""
	return calculate_roi_function(investment, profit)


# Tool 2
@mcp.tool()
def calculate_profit(revenue: float, cost: float) -> float:
	"""Calculate profit by subtracting cost from revenue.
	
	Args:
	revenue: Total revenue.
	cost: Total cost.

	Returns:
		Profit amount.
	"""
	return calculate_profit_function(revenue, cost)


# Tool 3
@mcp.tool()
def calculate_compound_interest(principal: float, annual_rate: float, years: float) -> float:
	"""Calculate compound interest.
	
	Args:
	principal: The initial amount invested.
	annual_rate: The annual interest rate (as a percentage).
	years: The time period (in years).

	Returns:
		The compound interest amount.
	"""
	return calculate_compound_interest_function(principal, annual_rate, years)


# Resource: Financial Calculation Guide
@mcp.resource(
	"finance://calculation-guide",
	mime_type="text/markdown"
)
def financial_calculation_guide() -> str:
	"""Provide a guide for financial calculations."""
	return """
	# Financial Calculation Guide

	## 1. Return on Investment (ROI)

	Formula:
	ROI = (Profit / Investment) * 100

	ROI measures the percentage return relative to the
	original investment.

	## 2. Profit

	Formula:
	Profit = Revenue - Cost

	Profit represents the amount remaining after
	subtracting costs from revenue.

	## 3. Compound Interest

	Formula:
	Final Amount = Principal * (1 + Rate / 100) ** Years

	This calculates the final amount using annual
	compounding.

	Important:
	- Interest rates are expressed as percentages.
	- Investment amounts must be non-negative.
	- ROI investment must be greater than zero.
	"""


# Prompt: Explain Financial Calculation
@mcp.prompt()
def explain_financial_result(
		calculation_type: str,
		result: str,
		inputs: str,
) -> str:
	"""
	Generate instructions for explaining a financial calculation.
	"""

	return f"""
You are a financial calculation assistant.

Explain the following calculation in simple language.

Calculation Type: {calculation_type}

Calculation Result: {result}

Input Values: {inputs}

Instructions:
1. Explain what the result represents.
2. Explain how the result was calculated.
3. Use simple, understandable language.
4. Do not invent additional financial figures.
5. Do not provide personalized investment advice.
"""
