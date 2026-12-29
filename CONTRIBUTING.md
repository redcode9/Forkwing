# Contributing

Bug reports, test results from your own projects and small fixes are all welcome.

## Change something

1. Fork the repository and start a branch from `develop`, for example `feature/csv-export`.
2. Make the change, with a test that fails without it.
3. Run the tests: `python3.11 -m unittest discover -s tests` and `npm test`. You need Python 3.11, Git and Node 22.18 or newer.
4. Open a pull request into `develop`. The `test` check must pass and one person must approve.

Keep commit subjects short and plain, such as `Fix empty exports`. Leave keys, private transcripts and local settings out.

## Change what the agent reads

Every word in [`SKILL.md`](skills/forkwing/SKILL.md) costs each user time and money. The file must stay below 6 KB. Say in the pull request which mistake of an agent your sentence prevents, and how you know. We test such changes with fixed [everyday wishes](docs/tests/scenarios.md) and [tickets](docs/tests/public-check.md), and drop them if the results do not get better.

## Repeat a test

The most useful thing you can give us is a result from another computer, model or project, also a bad one. Each [test page](docs/README.md) says how to run it.

Releases follow the [release policy](docs/install.md#release-policy). Your work is published under the [Apache License 2.0](LICENSE).
