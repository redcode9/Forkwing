# Contributing

Use Python 3.11+, Git and Node 22.18+ for the TypeScript lab. Run `python3.11 -m unittest discover -s tests -v` from the checkout. Include a regression test for behavior changes.

Use short English subjects such as `Fix empty exports`. Start `feature/csv-export` and `release/1.3.0` from `develop`. Start `hotfix/empty-orders` from production on `main`. Merge reviewed features into `develop` after CI. Merge tested releases and hotfixes into `main`, tag after CI and merge back into `develop`. Use explicit merge commits. The optional commit hook checks the branch, subject length and unexpected co-author trailers. Review it before enabling it locally with `git config --local core.hooksPath .githooks`. Keep required third-party attribution intact.

Use synthetic fixtures and publish only reviewed aggregate data. Leave credentials, private transcripts and local settings out of commits. Never start a paid run from CI. See [security](SECURITY.md) and [benchmark methods](docs/benchmarks.md).

Use stable tags only, in the form `vX.Y.Z`. Number releases in order and never skip one: after 1.6.0 comes 1.7.0 or 1.6.1. Follow the [release checks](docs/install.md#release-policy). Run `npm test` to verify installation from the packed tarball in a temporary project.
