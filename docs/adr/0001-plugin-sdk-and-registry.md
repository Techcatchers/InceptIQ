# 0001 · Plugin SDK and core's plugin registry

**Status:** accepted · **PRD:** 04 §1–§3, 05 §3, 06 §1, 13 §5–§6, 14 §3, 16 §3

## Context

Every connected system is a separate package (`plugins/<name>`, `iq_<name>`) that depends only on our SDK, so anyone can write one. The SDK imports neither `core` nor a plugin, no vendor name appears in `core/`, and nothing falls back silently.

## Decision

### 1. Types: pydantic v2, frozen, `extra="forbid"`

`inceptiq_sdk/records.py` holds what a plugin may return:

| Record | Holds |
|---|---|
| `Provenance` | the source system (the manifest's `id`), a stable ref there, its version (commit, hash, `updatedAt`) and when it was observed |
| `Node`, `Edge` | a thing in the source system, and a link between two, each with provenance. `EdgeKind` is closed (PRD 05 §2); `Node.kind` is open. |
| `Fact`, `Snapshot`, `ProbeResult` | one value about a node, a stored file with its SHA-256, and one input with its output |
| `Batch` | what an export returns: nodes, edges, facts and snapshots |

- **Money is integer cents.** `Fact.value` and `ProbeResult.output` refuse a float at any depth.
- Core adds the project and the *observed* label when it stores a record. Plugins never set them.
- Exports return lists, not streams.

### 2. Interface: two ABCs

- **`Plugin`** has no state. It names its config, credentials, scope, query and probe models, which give core the JSON Schema for each tool's arguments. `connect()` validates the config and credentials, then calls the plugin's `open()`.
- **`Connection`** holds the state and the verbs: `export_config`, `export_transactions`, `probe`, and the opt-in `subscribe` and `writeback`. `health()` is required.
- **An undeclared verb fails loudly, three ways:** `validate_plugin` refuses a verb that is declared but not written, or written but not declared; calling one raises `VerbNotSupported`; the registry never lists it.
- A verb's docstring is its description for an agent (PRD 14 §2), so one without its own is refused.
- Verb inputs are typed `Any` in the base classes, since pyright refuses a narrower override. `VerbSpec.call` checks the type at run time.
- Errors are in `inceptiq_sdk/errors.py`. **Plugins don't log:** they return records or raise, and core logs `plugin.*` around every call (PRD 16 §3).

### 3. Manifest

- `inceptiq_sdk/manifest.py` holds `Manifest`. **The model is the schema.** It is read from the package's `inceptiq-plugin.toml`.
- Category, auth, freshness and data classes are closed sets.
- `validate_plugin` also checks that `id` is the entry point's name and `version` is the installed package's.
- `min_core_version` is read but not enforced: the only field that isn't.

### 4. Registry: `core/integrations/registry.py`

- **It loads when the API and the worker start,** and checks every installed plugin, enabled or not, with no network call. Connections open on first use.
- **Any failure stops the process and names the plugin:** an import error, a bad manifest, a verb mismatch, an unknown ID in the enabled list, bad config, or two plugins whose environment prefixes collide.
- **`IQ_PLUGINS_ENABLED`** says which plugins are on.
- `VerbSpec` is what an agent tool would be built from. Nothing else in core calls a plugin's verbs.

### 5. Testkit: `inceptiq-sdk[testkit]`

A plugin's contract test subclasses `PluginContract` with one input per declared verb. It runs on recorded data with the network blocked (`make test-contract`), and checks that:
1. the entry point resolves and `validate_plugin` passes;
2. each declared verb returns something that survives a dump and re-read;
3. every record's provenance names this plugin;
4. undeclared verbs raise;
5. the same call twice gives equal results.

### 6. Config and credentials

- The SDK sees two mappings, config and credentials, and never reads the environment. Core builds them from `IQ_PLUGIN_<ID>_*`.
- **An unknown key or a missing required one stops boot.** A blank value counts as unset.
- Every credential field is a `SecretStr`, no config field may be, and a config error never prints the value.

### 7. Recorded mode

- **Every plugin ships recorded data; it is what the contract test runs.** A plugin splits into a source (fetches raw payloads) and a pure mapping (payload to records), and recorded mode swaps only the source, so the real mapping is tested.
- Payloads live in `iq_<name>/recorded/` and are synthetic or scrubbed (PRD 13 §6). A missing one raises `FixtureMissing`, never an empty result.
- **Recorded data can't pass as live:** only the testkit opens it, and `connect()` refuses a connection whose mode isn't the one asked for (ADR 0003 §1).

## Rejected

| § | Alternative | Why not |
|---|---|---|
| 1 | Dataclasses | No validation between plugin and core, and no JSON Schema for tool arguments. |
| 2 | `Protocol` | Optional verbs make it untrue, and it can't supply the methods that raise. |
| 3 | A hand-written JSON Schema file | A second source for the same fields. |
| 4 | Log a bad plugin and skip it | A silent fallback: an agent would lose tools without anyone knowing. |
| 4 | Connect to every system at boot | One vendor's outage would stop the API from starting. |
| 6 | The SDK reads the environment or a secret store | It ties plugins to one deployment. |
| 7 | Serialized records as fixtures | The mapping, which is the plugin's real code, would never run. |

## Consequences

- One set of payloads serves development and the contract test.
- Plugin authors take on pydantic as a dependency.
- **Not built:** webhooks (`subscribe`), writeback, running a plugin in its own process, and `min_core_version`.
