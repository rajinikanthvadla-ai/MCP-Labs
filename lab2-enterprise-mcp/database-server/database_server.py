import os
import json
import asyncpg
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
mcp = FastMCP("database-mcp-server")


async def get_pool():
    return await asyncpg.create_pool(DATABASE_URL, min_size=1, max_size=5)


@mcp.tool()
async def list_tables() -> str:
    """List all tables in the database with their row counts."""
    pool = await get_pool()
    async with pool.acquire() as conn:
        tables = await conn.fetch("""
            SELECT tablename FROM pg_tables
            WHERE schemaname = 'public'
            ORDER BY tablename;
        """)

        result = []
        for table in tables:
            count = await conn.fetchval(
                f"SELECT COUNT(*) FROM {table['tablename']}"
            )
            result.append({
                "table": table["tablename"],
                "row_count": count
            })

    await pool.close()
    return json.dumps(result, indent=2)


@mcp.tool()
async def describe_table(table_name: str) -> str:
    """Show the schema/columns of a database table.

    Args:
        table_name: Name of the table to describe
    """
    pool = await get_pool()
    async with pool.acquire() as conn:
        columns = await conn.fetch("""
            SELECT column_name, data_type, is_nullable, column_default
            FROM information_schema.columns
            WHERE table_name = $1
            ORDER BY ordinal_position;
        """, table_name)

    await pool.close()
    result = [{
        "column": c["column_name"],
        "type": c["data_type"],
        "nullable": c["is_nullable"],
        "default": c["column_default"]
    } for c in columns]
    return json.dumps(result, indent=2)


@mcp.tool()
async def run_query(sql: str) -> str:
    """Run a READ-ONLY SQL query against the database.
    Only SELECT statements are allowed.

    Args:
        sql: The SQL query to execute (SELECT only)
    """
    sql_upper = sql.strip().upper()
    if not sql_upper.startswith("SELECT"):
        return json.dumps({"error": "Only SELECT queries are allowed for safety"})

    forbidden = ["DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "TRUNCATE"]
    for word in forbidden:
        if word in sql_upper:
            return json.dumps({"error": f"Forbidden operation: {word}"})

    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(sql)

    await pool.close()
    result = [dict(row) for row in rows]

    for row in result:
        for key, value in row.items():
            if not isinstance(value, (str, int, float, bool, type(None))):
                row[key] = str(value)

    return json.dumps({
        "row_count": len(result),
        "data": result[:100]
    }, indent=2)


@mcp.tool()
async def get_table_sample(table_name: str, limit: int = 5) -> str:
    """Get a sample of rows from a table.

    Args:
        table_name: Name of the table
        limit: Number of sample rows (default: 5)
    """
    return await run_query(f"SELECT * FROM {table_name} LIMIT {limit}")


if __name__ == "__main__":
    mcp.run(transport="stdio")
