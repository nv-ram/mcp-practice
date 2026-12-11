from fastmcp import FastMCP

# Create an MCP server
mcp = FastMCP("MyPracticeServer")

@mcp.tool()
def get_dummy_weather(city: str) -> str:
    """Get the weather for a specific city (Mock data)."""
    return f"The weather in {city} is currently 72°F and sunny."

if __name__ == "__main__":
    mcp.run()
