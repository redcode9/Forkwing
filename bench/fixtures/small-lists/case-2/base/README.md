# Sunday kitchen

A volunteer cook sets up a menu as a list of (recipe, guests) pairs.
For example, `recipes.Recipe("Soup", 3, {"Rice": 100})` makes three servings.
`recipes.portions(recipe, guests)` rounds each ingredient up to whole grams and keeps the original spelling.
`cards.prep(recipe, guests)` prints a heading like `Soup (2)` then one line per ingredient, e.g. `Rice: 67 g`.

Use `menu.Week` for several days or pass a menu straight to `shopping.groceries(menu, pantry)`.
The result maps normalized ingredient names to positive shortages in grams. Pantry keys are already
lowercase with single spaces. `pantry.Pantry.cook` deducts a whole menu only if everything is in stock.
Pack prices are in cents. Kitchen weights use kg for exact positive multiples of 1000 g.

Run `python3.11 -m unittest discover` from this directory. Only the standard library is needed.
