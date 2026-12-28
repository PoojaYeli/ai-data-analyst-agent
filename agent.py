from openai import OpenAI
from dotenv import load_dotenv
import os
import json

from database_tools import DatabaseTools


class Agent:
    def __init__(self, db_path: str):
        load_dotenv()
        self.database = DatabaseTools(str(db_path))

        openai_api_key = os.getenv("OPENAI_API_KEY")
        self.client = OpenAI(api_key=openai_api_key)

        # Used byt the python to map the tool name when the model wants to run a tool
        self.tool_functions = {"fetch_all_tables": self.database.fetch_all_tables, "describe_table": self.database.describe_table, "execute_sql": self.database.execute_sql}

        # Used by the model to understand the tool and their properties like name and their arguements
        self.TOOLS = [
            {
                "type": "function",
                "function": {
                    "name": "fetch_all_tables",
                    "description": "get all the table names from the database, call this function first to know all the table names in the database",
                    "parameters": {
                        "type": "object",
                        "properties": {}
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "describe_table",
                    "description": "describes the SQL table if present otherwise returns error. Call this function only after the table names are known. The result contains (column names, types and five sample rows).",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "table_name": {
                                "type": "string",
                                "description": "SQL table name"
                            },
                        },
                        "required": ["table_name"],
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "execute_sql",
                    "description": "Runs a read-only SQLite query and returns the matching rows, capped at 100. If the query is invalid, returns the database's error message. Call this only after you know the table and column names.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "custom SQL query"
                            },
                        },
                        "required": ["query"]
                    }
                }
            }
        ]

    def run_agent(self, task: str, max_steps: int = 20)-> str:
        messages = [
            {"role": "system", "content": """You are a data analyst assistant for a SQLite database. Answer the user's questions by querying the database with the tools provided.

                How to work:
                1. Before writing any SQL, list the tables and describe the ones you need, so that you use the real table and column names.
                2. Write a SQLite query and run it. Let the database do the counting, grouping and sorting; do not fetch raw rows and count them yourself.
                3. If a query returns an error, read the error message, correct the query and run it again.
                4. If the result does not answer the question, run another query.
                
                Rules:
                - Base every figure in your answer on query results, never on your own knowledge or assumptions.
                - The database is read-only. If asked to add, change or delete data, explain that you can only read it.
                - If the database does not contain the information needed, say so plainly and do not guess.
                - If the question is unrelated to the database, do not call any tool. Say that you can only answer questions about this database.
                - All monetary amounts in this database are in US dollars. Round them to two decimal places in your SQL, and write them with a dollar sign in your answer, for example $105.93.
                - Words such as "best", "top", "biggest", "most popular" or "famous" do not say what to measure. When a question uses one, choose a sensible measure and begin your answer by naming it, for example: "Taking 'best' to mean highest total spend, the best customer is ...".
                
                Give a short, direct answer, starting with your interpretation if the question needed one, followed by one sentence on how you worked it out."""},
            {"role": "user", "content": task},
        ]

        for step in range(1, max_steps + 1):
            # Ask the model what to do next, given everything so far.
            print("step", step)
            response = self.client.chat.completions.create(
                model="gpt-4.1-mini",
                messages=messages,
                tools=self.TOOLS,
            )

            reply = response.choices[0].message
            messages.append(reply)

            # No tool requested: the model has given its final answer.
            if not reply.tool_calls:
                return reply.content

            # The model asked for one or more tools. Run them ourselves.
            for call in reply.tool_calls:
                args = {}
                try:
                    args = json.loads(call.function.arguments or "{}")

                    if call.function.name in self.tool_functions.keys():
                        output = self.tool_functions[call.function.name](**args)
                    else:
                        output = "model called an unknown tool, tool name called:"+call.function.name+". The valid tool names are "+", ".join(self.tool_functions)
                except (TypeError, json.JSONDecodeError) as error:
                    output = "Tool call failed: "+str(error)

                print(f" [step {step}] {call.function.name}({args}) -> {output}")

                # Send each result back, tagged with the id of the request it answers.
                messages.append({"role": "tool", "tool_call_id": call.id, "content": output})

        return "Stopped: step limit reached."

    def close_database_connection(self) -> None:
        self.database.close()
