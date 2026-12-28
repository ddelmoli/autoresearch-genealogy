"""An example shard table inside a code fence is not a real shard. Invented names."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shard_manifest import load_shard_manifest  # noqa: E402

TABLE = "| File | Region | Content |\n|---|---|---|\n| [[Family_Tree_{0}]] | {0} | x |\n"


def load(text):
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, "Family_Tree.md"), "w", encoding="utf-8") as f:
            f.write(text)
        return str(load_shard_manifest(d))


fenced = "```markdown\n" + TABLE.format("Example") + "```\n"
assert "Example" not in load(fenced), "a fenced example was read as a shard"
both = load(fenced + "\n" + TABLE.format("Coastal"))
assert "Coastal" in both and "Example" not in both, both
assert "Coastal" in load(TABLE.format("Coastal"))
print("test_shard_manifest_fence: ok")
