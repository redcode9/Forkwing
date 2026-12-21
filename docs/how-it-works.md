# How Forkwing works

Ask for a change and say what must keep working. The lead is the coding agent you are already talking to. A worker is another agent the host allows it to use.

```mermaid
flowchart TD
    A["You ask for a change"] --> B["The lead decides how to test it"]
    B --> C{"Can the work split safely?"}
    C -->|No| D["The lead makes the change"]
    C -->|Yes| E["Each worker gets one task"]
    E --> F["The lead combines the changes"]
    D --> G{"Do the tests pass?"}
    F --> G
    G -->|Yes| H["Show the change and the evidence"]
    G -->|No| I["Fix it within budget or explain the blocker"]
```

## Example · Export orders

The lead agrees on the CSV columns and who may download them. With independent copies and permission to delegate, one worker can implement the API while another adds the download button. Without isolation the edits run in sequence. The final check covers both a successful download and an unauthorized request.

The host enforces permissions. Forkwing recommends actions and checks evidence. It never needs a provider API key.

## See the decision locally

From the Forkwing checkout, run these commands against the same example.

```sh
fw=skills/forkwing/scripts/forkwing.py
python3.11 "$fw" decide < tests/fixtures/state.json
python3.11 "$fw" handoff < tests/fixtures/state.json
```

The first command suggests two workers. The second prints only the API assignment. Neither command starts an agent.

## Remove the skill

Set `project` to the same project used during installation. Move the skill out of the discovery directory to keep a backup.

```sh
backup=$(mktemp -d) && mv "$project/.agents/skills/forkwing" "$backup/forkwing"
```

[Architecture](architecture.md) · [Host support](compatibility.md) · [Toolkit](../skills/forkwing/references/toolkit.md)
