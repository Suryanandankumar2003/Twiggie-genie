"""The M6 evaluation: official intents, the real agent, verified outcomes.

    catalogue.py     the official files and our own simple rules, for judging
    client.py        a user of the public API (evaluation token, chat, cart, orders)
    customer.py      what the simulated customer says: fixed rules, no AI
    judge.py         was the intent fulfilled, and was a rule broken?
    local_server.py  the real app on a temporary database, for a local run
    report.py        numbers, and the JSON, CSV and Markdown reports

Start it with ``python scripts/run_evaluation.py``. Not part of the deployed app.
"""
