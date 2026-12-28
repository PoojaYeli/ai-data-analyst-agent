# AI Data Analyst Agent

Ask a question in plain English and get an answer from a SQL database. The agent looks at the schema, writes its own SQL, runs it, fixes the query if it fails, and explains how it got the result.

I built it without an agent framework, to understand how the loop and the tools work underneath.

<img width="1887" height="800" alt="{47777DBE-1BEC-4DD1-B007-31DB903AFBD0}" src="https://github.com/user-attachments/assets/88128a09-ff67-42e1-8aa8-2c9d132d35a3" />


## How it works

The model is called in a loop. On each step it either answers or asks for one of three tools, which my code runs and reports back:

| Tool | What it does |
|---|---|
| `fetch_all_tables` | Lists the tables in the database |
| `describe_table` | Returns a table's columns, types and five sample rows |
| `execute_sql` | Runs a query and returns the rows, or the database's error message |

A few choices I made along the way:

- The database connection is read-only, so the model cannot change or delete data whatever SQL it writes.
- Errors (bad SQL, wrong arguments, unknown tool) go back to the model as text, so it can correct itself.
- Query results are capped at 100 rows to keep the model's context small.

## Testing

I tested it by hand on 29 questions with `gpt-4.1-mini`, one run each: 25 valid, 4 partially valid, 0 invalid. The questions, reference SQL, answers and notes are in [`Test_cases.csv`](Test_cases.csv).

The partial results show two weaknesses: the agent doesn't always say when it has made an assumption, and it sometimes decides data is missing from the table names without looking inside the tables.

## Running it

You need Python 3.10 or newer and an OpenAI API key.

```
git clone https://github.com/YOUR-USERNAME/YOUR-REPO-NAME.git
cd YOUR-REPO-NAME
pip install -r requirements.txt
```

Copy `.env.example` to `.env`, add your key, then run:

```
streamlit run app.py
```

## Limitations

- Each question is answered on its own, so follow-up questions don't work.
- Testing was manual and single-run.
- SQLite only.

The data is the Chinook sample database, a fictional music store used for SQL practice.
