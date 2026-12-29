# OpenCode activation controls

Run from the project root on macOS with ripgrep on PATH. Supply the trusted native executable from OpenCode 1.19.6 for macOS arm64.

```sh
python3.11 -m bench.opencode_activation --binary out/host-tools/package/bin/opencode --controls --seed 22
python3.11 -m unittest tests.unit.test_opencode_activation
```

The [scripted loopback provider](../../bench/opencode_activation.py) requests the skill when the host declares the tool, then completes. Each condition gets a fresh home and project. The inert condition retains the real skill's frontmatter and substitutes a unique marker for its body. The absent condition installs no skill. The probe checks the next outbound request for exactly one matching tool result, the expected marker and leakage of either marker outside that result. The absent arm requires an explicit skill-not-found message. A missing tool declaration or matching result blocks the observation.

On 22 December 2026, seed 22 produced the orders inert/absent/real, absent/inert/real and inert/absent/real. All nine runs completed with exit code 0 and three requests each. A first pass checked the two markers only. After review we repeated all nine runs requiring explicit absence and rejecting duplicate results.

| Condition | Matching result in stricter repeat | Unexpected marker elsewhere |
|---|---|---|
| Real | 3/3 with Forkwing body marker only | 0/3 |
| Inert | 3/3 with inert marker only | 0/3 |
| Absent | 3/3 with explicit missing skill and no marker | 0/3 |

This tests delivery of two specific strings under forced invocation. It does not measure voluntary selection, model compliance or coding quality. No external model was used. The [local coding runs](../tests/local-pair.md) use a different activation path.
