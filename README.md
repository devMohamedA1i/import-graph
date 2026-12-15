# dev-import-graph

Builds module dependency graphs from Python imports, detects circular imports via SCCs, and enforces layer-boundary rules. A Python package for developer tooling, ASTs, code generators, and linters that runs locally, with a test suite designed to pass completely offline.

## Problem

Circular imports and layer violations surface as runtime import errors. This tool maps the internal import graph statically (absolute and relative imports) and reports cycles and boundary breaches.

## Quickstart

1. Install:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

2. Scan a package tree:

```bash
dev-import-graph src/ --fail-on-violations
```

3. With layer rules from JSON:

```bash
dev-import-graph src/ --rules layers.json --format json
```

## Architecture

Module names derive from paths relative to the scanned root (`__init__.py` collapses to the package). Cycles are strongly connected components (Tarjan) with >1 module. Layer rules forbid `from` prefixes importing `forbidden` prefixes.

## Usage

```python
from dev_import_graph import build_graph, find_cycles

graph = build_graph("src")
print(find_cycles(graph))
```

CLI flags: positional `root`, `--rules PATH`, `--format {text,json}`, and `--fail-on-violations`.

## License

Apache-2.0. See [LICENSE](LICENSE).
