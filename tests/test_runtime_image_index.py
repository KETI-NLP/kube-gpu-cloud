"""Virtual tree equivalence and work bounds, never GPU/allocation evidence."""

import io
import itertools
from copy import deepcopy

import pytest
import test_runtime_image as fixtures
from gpu_platform_agent import runtime_image as module


class ReferenceIndex:
    """Original full-scan algorithm, retained only as an independent TEST oracle."""

    def __init__(self, tree):
        self.tree = tree

    def put(self, path, node):
        self.tree[path] = node

    def erase(self, path, *, children=False):
        for name in tuple(self.tree):
            if (
                name.startswith(path + "/")
                or not children
                and name == path
                or children
                and not path
            ):
                del self.tree[name]


@pytest.mark.parametrize("path", ["", "a", "a/b", "a/b/c", "a/bb", "missing"])
@pytest.mark.parametrize("children", [False, True])
def test_prefix_erase_matches_legacy_with_sparse_ancestors_and_hardlinks(path, children):
    file = dict(type="file", size=0)
    original = {
        "": dict(type="directory"),
        "a/b/c": file,
        "a/bb/c": file,
        "a/b/cc": dict(type="directory"),
        "ab/c": file,
        "root": file,
    }
    expected, actual = original.copy(), original.copy()
    ReferenceIndex(expected).erase(path, children=children)
    module._LayerTreeIndex(actual).erase(path, children=children)
    assert actual == expected
    assert all(actual[name] is original[name] for name in actual)


def test_repeated_erasure_reinsertion_and_opaque_root_preserve_exact_semantics():
    actual, expected = {}, {}
    indexed, reference = module._LayerTreeIndex(actual), ReferenceIndex(expected)
    operations = [
        ("put", "a/b/c"),
        ("put", "a/bb/c"),
        ("erase", "a/b"),
        ("put", "a/b/d"),
        ("children", "a"),
        ("put", "a/z"),
        ("put", "root"),
        ("children", ""),
        ("put", "a/b/c"),
        ("erase", "a"),
        ("put", "a/b/d"),
        ("erase", "missing"),
    ]
    for operation, path in operations:
        for index in (indexed, reference):
            if operation == "put":
                index.put(path, dict(type="file", value=path))
            else:
                index.erase(path, children=operation == "children")
        assert actual == expected


@pytest.mark.parametrize("order", list(itertools.permutations(range(3))))
def test_layer_whiteout_file_directory_symlink_and_forward_hardlink_equivalence(monkeypatch, order):
    e = fixtures.entry
    lower = fixtures.tar(
        [
            e("base", "directory"),
            e("base/remove", content=b"lower"),
            e("base/keep", content=b"keep"),
            e("target", "directory"),
            e("target/old", content=b"old"),
            e("alias", "symlink", "target"),
        ]
    )
    higher = [
        e("base/.wh.remove", content=b""),
        e("base/new", content=b"new"),
        e("target/.wh..wh..opq", content=b""),
    ]
    layers = [
        lower,
        fixtures.tar(
            [higher[n] for n in order]
            + [
                e("alias/new", content=b"link-parent"),
                e("forward", "hardlink", "future"),
                e("future", content=b"future"),
                e("replace", "directory"),
                e("replace/child", content=b"child"),
            ]
        ),
        fixtures.tar(
            [
                e("replace", content=b"now-file"),
                e("base/.wh..wh..opq", content=b""),
                e("base/final", content=b"final"),
            ]
        ),
    ]
    result = []
    for index_class in (module._LayerTreeIndex, ReferenceIndex):
        monkeypatch.setattr(module, "_LayerTreeIndex", index_class)
        tree = {}
        for layer in layers:
            module.layer_tree(io.BytesIO(layer), tree)
        assert tree["forward"] is tree["future"]
        result.append(
            (
                deepcopy(tree),
                module.tree_digest(
                    tree, {path: id(node) for path, node in tree.items() if node["type"] == "file"}
                ),
            )
        )
    assert result[0] == result[1]


def test_many_new_files_visit_lower_names_once_not_per_file():
    class CountingTree(dict):
        visits = 0

        def __iter__(self):
            self.visits += len(self)
            return super().__iter__()

    tree = CountingTree({"existing": dict(type="file")})
    layer = fixtures.tar([fixtures.entry(f"new-{n}", content=b"x") for n in range(3000)])
    module.layer_tree(io.BytesIO(layer), tree)
    assert len(tree) == 3001 and tree.visits == 1
    assert tree["new-2999"]["sha256"] == fixtures.hashlib.sha256(b"x").hexdigest()


def test_index_is_local_to_each_layer_and_does_not_retain_foreign_tree():
    layer = fixtures.tar(
        [fixtures.entry("directory", "directory"), fixtures.entry("directory/f", content=b"x")]
    )
    first, second = {}, {}
    module.layer_tree(io.BytesIO(layer), first)
    module.layer_tree(io.BytesIO(layer), second)
    assert first == second and first is not second
    assert first["directory/f"] is not second["directory/f"]
    module.layer_tree(
        io.BytesIO(fixtures.tar([fixtures.entry(".wh.directory", content=b"")])), first
    )
    assert first == {} and "directory/f" in second
