from dev_import_graph import build_graph, check_layers, find_cycles
from dev_import_graph.cli import main


def make_pkg(root):
    pkg = root / "pkg"
    pkg.mkdir(parents=True)
    (pkg / "__init__.py").write_text("")
    (pkg / "a.py").write_text("from pkg import b\n")
    (pkg / "b.py").write_text("from pkg import a\n")
    (pkg / "c.py").write_text("import os\n")
    return root


def test_cycle_detection(tmp_path):
    graph = build_graph(make_pkg(tmp_path))
    cycles = find_cycles(graph)
    assert any(set(c) == {"pkg.a", "pkg.b"} for c in cycles)
    assert graph["edges"]["pkg.c"] == []


def test_layer_rules(tmp_path):
    graph = build_graph(make_pkg(tmp_path))
    violations = check_layers(graph, [{"from": "pkg.a", "forbidden": "pkg.b"}])
    assert violations and violations[0]["from"] == "pkg.a"


def test_cli(tmp_path, capsys):
    make_pkg(tmp_path)
    assert main([str(tmp_path), "--format", "json", "--fail-on-violations"]) == 1
    assert '"cycles"' in capsys.readouterr().out
