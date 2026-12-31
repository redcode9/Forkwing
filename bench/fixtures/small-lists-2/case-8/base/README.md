# The Corner Post

A neighbourhood newsletter assembled from short plain-text articles.
Editors work on an issue in memory. Start with `desk.issue(title)`, then
call `desk.submit(issue, title, author, section, body)` for each story.
The returned article is the one stored in the issue. Article numbers start
at one in each issue. Different articles may share a title.

Use `desk.approve(article)` to clear a story for publication. Editing
the body sends it back to draft. The email and contents list include only
approved articles, in submission order. Section names are case sensitive.
The mailing header uses "Title — Author". The website uses the same
heading and a link made from the article number and a lowercase ASCII slug.

Blank lines separate paragraphs. Within a paragraph we collapse whitespace
to single spaces. A word is a run of non-whitespace characters, including
any punctuation. Reading time allows 200 words per minute, rounded up.
The editor's report covers drafts as well as approved stories.

## Running the tests

From this directory run `node --test` with Node 20. No packages are needed.
