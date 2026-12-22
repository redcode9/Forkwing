# Import

`run(store, rows)` books transfers. Each row is `dict(id, source, target, cents)` with a unique `id`.

- The process can stop between any two calls to the store. The next `run` with the same rows must finish the job. In the end every row has moved its money exactly once.
- The store saves one key at a time. `put` and `delete` are atomic. There are no transactions and nothing else survives a stop. Do not change `store.py`.
- Later files can repeat old rows and add new ones, in any order. Repeated rows change nothing.
- An `id` that comes back with other data is an error. `run` raises `ValueError` and books no row of that file.
- A row can move money within one account. The balance stays the same.
- `balance(store, account)` returns an `int`, 0 for an unknown account. Existing installations store plain `int` balances under `balance:<account>`. They must keep their value.
