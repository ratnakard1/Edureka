"""
Main DBA Command Executor
Interactive CLI and programmatic interface for natural language DBA commands
"""
import os
import asyncio
import contextlib
from dotenv import load_dotenv
from agents import Runner, trace, gen_trace_id
from dba_agent import dba_agent

load_dotenv(override=True)


class DBAExecutor:
    """Main executor for DBA commands"""
    
    def __init__(self):
        self.trace_enabled = os.getenv("ENABLE_TRACING", "false").lower() == "true"
    
    async def execute(self, command: str) -> str:
        """
        Execute a natural language DBA command
        
        Args:
            command: Natural language command (e.g., "Kill session 12345", "Check for blocking")
            
        Returns:
            Result of the command execution
        """
        trace_id = None
        if self.trace_enabled:
            trace_id = gen_trace_id()
            print(f"View trace: https://platform.openai.com/traces/trace?trace_id={trace_id}")
        
        try:
            with trace("DBA Command Execution", trace_id=trace_id) if trace_id else contextlib.nullcontext():
                result = await Runner.run(
                    dba_agent,
                    command,
                )
                return str(result.final_output)
        except Exception as e:
            return f"Error executing command: {str(e)}"
    
    async def execute_interactive(self):
        """Run interactive CLI for DBA commands"""
        print("=" * 80)
        print("DBA Command Executor - Natural Language Database Administration")
        print("=" * 80)
        print("\nExamples:")
        print("  - 'List all active sessions'")
        print("  - 'Kill session 12345'")
        print("  - 'Check for blocking sessions'")
        print("  - 'Resolve blocking by killing session 67890'")
        print("  - 'Copy data from users to users_backup'")
        print("  - 'Copy table orders to orders_archive where status = completed'")
        print("\nType 'exit' or 'quit' to end the session.\n")
        
        while True:
            try:
                command = input("\nDBA> ").strip()
                
                if not command:
                    continue
                
                if command.lower() in ['exit', 'quit', 'q']:
                    print("\nExiting DBA Command Executor. Goodbye!")
                    break
                
                print(f"\nExecuting: {command}\n")
                print("-" * 80)
                
                result = await self.execute(command)
                print(result)
                print("-" * 80)
                
            except KeyboardInterrupt:
                print("\n\nInterrupted. Type 'exit' to quit.")
            except EOFError:
                print("\n\nExiting DBA Command Executor. Goodbye!")
                break
            except Exception as e:
                print(f"\nError: {str(e)}")


async def main():
    """Main entry point"""
    executor = DBAExecutor()
    
    # Check if running as script with command argument
    import sys
    if len(sys.argv) > 1:
        # Execute single command
        command = " ".join(sys.argv[1:])
        result = await executor.execute(command)
        print(result)
    else:
        # Run interactive mode
        await executor.execute_interactive()


if __name__ == "__main__":
    asyncio.run(main())
