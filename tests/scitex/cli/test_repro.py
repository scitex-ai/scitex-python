#!/usr/bin/env python3
"""``scitex repro``: distinct IDs, and hashes of contents without running code."""

import hashlib
import json

import numpy as np
import pytest
from click.testing import CliRunner

from scitex.cli.repro import repro


class _Payload:
    """Unpickling this object creates the file ``target``."""

    def __init__(self, target):
        self.target = target

    def __reduce__(self):
        return open, (self.target, "w")


def _run(*args):
    return CliRunner().invoke(repro, [str(a) for a in args])


def _digest(*args):
    result = _run("hash", *args)
    assert result.exit_code == 0, result.output
    return result.stdout.split()[0]


def test_ids_with_a_custom_length_differ():
    # Arrange
    args = ["get-id", "--length", "12", "--count", "5", "--json"]
    # Act
    ids = json.loads(_run(*args).output)
    # Assert
    assert len(set(ids)) == 5


def test_length_counts_the_random_characters():
    # Arrange
    args = ["get-id", "--length", "12", "--json"]
    # Act
    (new_id,) = json.loads(_run(*args).output)
    # Assert
    assert len(new_id.rsplit("_", 1)[1]) == 12


def test_hashing_an_object_array_runs_nothing(tmp_path):
    # Arrange
    marker = tmp_path / "ran"
    path = tmp_path / "x.npy"
    np.save(path, np.array([_Payload(str(marker))], dtype=object), allow_pickle=True)
    # Act
    result = _run("hash", path)
    # Assert
    assert (marker.exists(), result.exit_code) == (False, 1)


def test_raw_hashes_the_bytes_of_an_object_array(tmp_path):
    # Arrange
    path = tmp_path / "x.npy"
    np.save(path, np.array([{"a": 1}], dtype=object), allow_pickle=True)
    # Act
    digest = _digest(path, "--raw")
    # Assert
    assert digest == hashlib.sha256(path.read_bytes()).hexdigest()


def test_algorithm_is_used_for_arrays(tmp_path):
    # Arrange
    arr = np.arange(5)
    np.save(tmp_path / "x.npy", arr)
    # Act
    digest = _digest(tmp_path / "x.npy", "--algorithm", "md5")
    # Assert
    assert digest == hashlib.md5(arr.tobytes()).hexdigest()


def test_checkpoints_that_differ_in_one_weight_hash_differently(tmp_path):
    # Arrange: large enough that printing the tensor would abbreviate it
    torch = pytest.importorskip("torch")
    weights = torch.zeros(5000)
    torch.save({"w": weights}, tmp_path / "a.pt")
    weights[2500] = 1.0
    torch.save({"w": weights}, tmp_path / "b.pt")
    # Act
    digests = {_digest(tmp_path / "a.pt"), _digest(tmp_path / "b.pt")}
    # Assert
    assert len(digests) == 2


def test_checkpoint_with_objects_runs_nothing(tmp_path):
    # Arrange
    torch = pytest.importorskip("torch")
    marker = tmp_path / "ran"
    torch.save({"w": _Payload(str(marker))}, tmp_path / "a.pt")
    # Act
    result = _run("hash", tmp_path / "a.pt")
    # Assert
    assert (marker.exists(), result.exit_code) == (False, 1)


# EOF
