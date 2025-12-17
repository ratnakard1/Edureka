"""
Example usage of the DBA Command Executor
Demonstrates programmatic usage of the executor
"""
import asyncio
from dba_executor import DBAExecutor


async def example_usage():
    """Example of using the DBA executor programmatically"""
    executor = DBAExecutor()
    
    # Example 1: List all sessions
    print("Example 1: Listing all active sessions")
    print("=" * 80)
    result = await executor.execute("List all active sessions")
    print(result)
    print("\n")
    
    # Example 2: Check for blocking
    print("Example 2: Checking for blocking sessions")
    print("=" * 80)
    result = await executor.execute("Check for blocking sessions")
    print(result)
    print("\n")
    
    # Example 3: Copy data (commented out - requires actual tables)
    # print("Example 3: Copying data")
    # print("=" * 80)
    # result = await executor.execute("Copy data from users to users_backup")
    # print(result)
    # print("\n")


if __name__ == "__main__":
    asyncio.run(example_usage())
