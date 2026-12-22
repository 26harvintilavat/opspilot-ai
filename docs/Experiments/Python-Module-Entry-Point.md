# Python Module Entry Point Experiment

## Objective

Understand the difference between executing a Python module
directly and importing it into another module.

## Concept

Python provides a special built-in variable called **name**.

When a module is executed directly, its **name** is set to
"**main**".

When imported, its **name** identifies the imported module.

## Experiment 1 - Conditional Entry Point

```python
def main():
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
```

### Commands

```powershell
uv run python -m opspilot_ai.server
```

```powershell
uv run python -c "import opspilot_ai.server; print('Import successful')"
```

### Expected Result

Executing the module starts the MCP server.

Importing the module creates the server object but does
not automatically start its communication loop.

## Experiment 2 - Unconditional Entry Point

```python
def main():
    mcp.run(transport="stdio")


main()
```

### Expected Result

Importing the module would also start the server because
main() is called unconditionally.

This could prevent imported modules from being used
normally during automated testing.

## Conclusion

The conditional entry point separates module definition
from application execution.

This makes our server reusable, importable and testable.

## OpsPilot Decision

Retain the following pattern:

```python
if __name__ == "__main__":
    main()
```

## Related Notes

- [[MCP-Architecture]]
- [[ADR-002-FastMCP]]
