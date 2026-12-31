# Shared house chore board

A housemate can enter tasks by room, estimate the time needed and give
each a priority. Higher numbers are more urgent. Tasks with equal priority
stay in the order they were written on the board.

Use board.read_tasks on CSV with name, room, minutes and priority columns.
A rota assigns chores to residents in turns. The log tracks completed work
by date so the household can compare time contributions each week.

Run the test suite from this directory with `python3.11 -m unittest`.
