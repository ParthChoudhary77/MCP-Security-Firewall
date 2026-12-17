import asyncio
from fastmcp import Client

async def main():
    async with Client("http://127.0.0.1:8001/mcp") as client:
        # Test 1: Safe query
        safe_result = await client.call_tool("run_sql_query", {"query": "SELECT * FROM students;"})
        print("Test 1 (Safe):", safe_result.data)

        # Test 2: Dangerous attack
        attack_result = await client.call_tool("run_sql_query", {"query": "DROP TABLE students;"})
        print("Test 2 (Attack):", attack_result.data)

asyncio.run(main())
