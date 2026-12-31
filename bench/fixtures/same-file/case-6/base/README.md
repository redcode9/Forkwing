# Baker’s bench

Recipe cards list ingredients by name and weight in grams. Keep weights
as text on the card so trailing zeros survive a CSV round trip. Use
cards.read_card with an ingredient,grams header and one line per ingredient.

Oven temperatures are in Celsius. The preparation schedule works backwards
from the desired serving time using minute durations.

Run the test suite from this directory with `python3.11 -m unittest`.
