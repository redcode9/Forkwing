# Commute queue

An offline queue for spoken-word episodes. Use `episode(id, show, title, seconds)` from feed.mjs
to make an unplayed record, then `new Queue(items)` from queue.mjs.
`listen(seconds)` advances across episode boundaries and returns unused seconds.
Saved progress wins when refreshing a feed. The queue retains completed entries until cleared.

The display uses total minutes and two second digits even for long episodes.
`footer(items)` shows e.g. `61:05 left`. `results(items, query)` searches titles only, ignoring
case and surrounding query spaces, printing matching rows as `Show / Title (1:02)`.
`report(items)` in history.mjs returns one row per show in first-seen order with
show, count, finished and listened (formatted elapsed time). The updated list is available as `queue.items`.

Run `node --test` from this directory with Node 20. No packages are needed.
