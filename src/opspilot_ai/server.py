from fastmcp import FastMCP

mcp = FastMCP(
    name="OpsPilot AI",
    instructions=(
        "A read-only cloud operations assistant designed to retrieve "
        "AWS infrastructure information and support incident investigation."
    ),
)


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
