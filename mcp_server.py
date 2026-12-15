"""Optional stdio entry point. No running HTTP service required."""
from mcp.server.fastmcp import FastMCP
from simulation import Scenario, simulate

server = FastMCP("Forward simulation")


@server.tool()
def simulate_interventions(scenario: Scenario) -> dict:
    """Estimate conditional payoffs and sampling errors for timed interventions."""
    return simulate(scenario)


if __name__ == "__main__":
    server.run(transport="stdio")
