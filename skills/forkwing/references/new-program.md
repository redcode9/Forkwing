# A new program from a wish

For a new program that stands alone, from a few lines by someone who will use it. Not for
a page or function in an existing project, a small script or a full specification.

The lines name the main things. People cannot know what they forgot. Think of the rest,
but do not decide for them: what changes access, data, cost or behavior stays an open
question, as in "Unclear request" of the skill. If nobody can answer, take the careful way
and say so at the end.

## Before the first line of code

Think this through in a few lines. Do not write it into the project.

1. **The person.** Who uses it, how often, on what device, with which things of their own.
2. **Each point of the wish as that person means it.** What do the things they bring really
   look like, in all usual forms? What will they do with what comes out?
3. **What they would miss after a week.** Choose at most two small extras that people who do
   this every day use most. Leave out what needs explaining or gets in the way of the main
   job.
4. **What makes it theirs.** One idea for the look that fits the subject, with pictures,
   colors and words from that world.

Then stop being the maker. You advise this person. Go through the wish once more and look for
places where the plan gives less than they expect:

- A rule that holds on one screen or for one user, but not for the others who do the same.
- An action of theirs after which nothing to see remains, or a result that is gone too soon.
- A second phone or window that undoes what the first one saved.
- An unlikely value that is saved without a question.
- Something they enter or close and can never correct or take back.

Repair in the plan what the wish already decides. This adds no features. What needs a decision
of that person is an open question.

Build all of it from the start and test the extras too.

## The clumsy user

People do the right thing in the wrong way. When the tests pass, choose the lines that can
happen in this program. Rules and odd input go into your tests. Use goes into your two or
three calls of `look.py`, many steps in one call. Use made-up data, never the person's own.

- Does it with the keyboard instead of the mouse, or too early, or twice.
- Leaves something half done, goes elsewhere and comes back.
- Enters nothing, zero, less than zero, far too much, the same again, odd signs.
- Changes or deletes something that is used elsewhere, and notices the mistake later, also
  after a restart.
- Brings a file from another program or country, or one with a broken part.
- Has nothing in it yet, or hundreds of things. Does nothing at all for a while.

Look also at the fullest screen it can reach: the longest list, row or name, the end of a game.
The start always looks good. If something gets printed, go there
and add the step `print`.

Round results to the nearest, as banks and calculators do, unless the wish or the trade has
another rule.

Nothing may be lost, left out or changed without a word. What was saved is replaced only on
purpose: if the program cannot tell a correction from something new, it keeps both or asks.
What is typed but not saved yet stays when the page is drawn again or another button is
pressed, unless that button is there to discard it. A text that is too long gets a reason and
is not cut.
Try each extra together with everything the wish asked for.

Repair the worst first, in one go, try it once more and stop.

At the end say in one sentence which extras you added.
