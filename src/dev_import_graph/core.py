"""Module import graph: cycles via SCCs and layer-boundary enforcement."""

from __future__ import annotations

import ast
from collections import defaultdict
from pathlib import Path


def module_name_for(path, root):
    relative = Path(path).relative_to(root)
    parts = list(relative.parts)
    if parts[-1] == "__init__.py":
        parts = parts[:-1]
    else:
        parts[-1] = parts[-1][:-3]
    return ".".join(parts)


def _resolve_imports(tree, module, known):
    deps = set()
    package = module.rsplit(".", 1)[0] if "." in module else ""
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name in known or alias.name.split(".")[0] in known:
                    deps.add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = package.split(".")
                if node.level > 1:
                    base = base[: -(node.level - 1)] if node.level - 1 <= len(base) else []
                target = ".".join([*base, *([node.module] if node.module else [])])
            else:
                target = node.module or ""
            if target in known:
                deps.add(target)
            for alias in node.names:
                full = f"{target}.{alias.name}" if target else alias.name
                if full in known:
                    deps.add(full)
    deps.discard(module)
    return sorted(deps)


def build_graph(root):
    base = Path(root)
    files = {}
    for path in sorted(base.rglob("*.py")):
        if any(part in {"__pycache__", ".venv", "venv"} for part in path.parts):
            continue
        files[module_name_for(path, base)] = path
    known = set(files)
    edges = {}
    for module, path in files.items():
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        edges[module] = _resolve_imports(tree, module, known)
    return {"modules": sorted(known), "edges": edges, "root": str(base)}


def find_cycles(graph):
    index_counter = [0]
    stack, on_stack = [], set()
    indices, lowlinks, result = {}, {}, []

    import sys

    sys.setrecursionlimit(10000)

    def strongconnect(node):
        indices[node] = lowlinks[node] = index_counter[0]
        index_counter[0] += 1
        stack.append(node)
        on_stack.add(node)
        for dep in graph["edges"].get(node, []):
            if dep not in graph["edges"]:
                continue
            if dep not in indices:
                strongconnect(dep)
                lowlinks[node] = min(lowlinks[node], lowlinks[dep])
            elif dep in on_stack:
                lowlinks[node] = min(lowlinks[node], indices[dep])
        if lowlinks[node] == indices[node]:
            component = []
            while True:
                member = stack.pop()
                on_stack.discard(member)
                component.append(member)
                if member == node:
                    break
            if len(component) > 1:
                result.append(sorted(component))

    for node in graph["modules"]:
        if node not in indices:
            strongconnect(node)
    return result


def check_layers(graph, rules):
    violations = []
    for rule in rules or []:
        source_prefix = str(rule.get("from", ""))
        forbidden = str(rule.get("forbidden", ""))
        for module, deps in graph["edges"].items():
            if source_prefix and not (
                module == source_prefix or module.startswith(source_prefix + ".")
            ):
                continue
            for dep in deps:
                if dep == forbidden or dep.startswith(forbidden + "."):
                    violations.append({"from": module, "to": dep, "rule": rule})
    return violations


def dependents(graph, module):
    reverse = defaultdict(set)
    for source, deps in graph["edges"].items():
        for dep in deps:
            reverse[dep].add(source)
    seen, stack = set(), [module]
    while stack:
        current = stack.pop()
        for parent in reverse.get(current, set()):
            if parent not in seen:
                seen.add(parent)
                stack.append(parent)
    return sorted(seen)
