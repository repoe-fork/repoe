import importlib.util
import sys
import types
from pathlib import Path


def test_cli_forwards_download_cache_directory(monkeypatch):
    calls = {}

    class SampleParser:
        def __init__(self, **kwargs):
            calls["parser"] = kwargs

        def write(self):
            pass

    repo_root = Path(__file__).parents[1]
    repoe_package = types.ModuleType("RePoE")
    repoe_package.__path__ = [str(repo_root / "RePoE")]
    repoe_package.__DATA_PATH__ = "data/"
    repoe_package.__POE2_DATA_PATH__ = "poe2/"
    parser_package = types.ModuleType("RePoE.parser")
    parser_package.__path__ = [str(repo_root / "RePoE" / "parser")]
    modules = types.ModuleType("RePoE.parser.modules")
    modules.get_parser_modules = lambda: [SampleParser]
    poe2_modules = types.ModuleType("RePoE.parser.poe2")
    poe2_modules.get_poe2_modules = lambda: []
    util = types.ModuleType("RePoE.parser.util")

    def load_file_system(*args, **kwargs):
        calls["filesystem"] = (args, kwargs)
        return object()

    util.load_file_system = load_file_system
    util.create_relational_reader = lambda *args: object()
    util.get_cdn_url = lambda _: "https://cdn.example/1.2.3/"
    for name, module in (
        ("RePoE", repoe_package),
        ("RePoE.parser", parser_package),
        ("RePoE.parser.modules", modules),
        ("RePoE.parser.poe2", poe2_modules),
        ("RePoE.parser.util", util),
    ):
        monkeypatch.setitem(sys.modules, name, module)

    spec = importlib.util.spec_from_file_location("RePoE.run_parser", repo_root / "RePoE" / "run_parser.py")
    run_parser = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, "RePoE.run_parser", run_parser)
    spec.loader.exec_module(run_parser)
    monkeypatch.setattr(
        sys,
        "argv",
        ["repoe", "all", "--file", "local.ggpk", "--cache-dir", "/tmp/repoe-cache"],
    )

    run_parser.main()

    assert calls["filesystem"] == (("local.ggpk",), {"download_cache_dir": "/tmp/repoe-cache"})
    assert calls["parser"]["file_system"] is not None
