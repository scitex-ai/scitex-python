#!/usr/bin/env python3
"""``scitex pkg audit`` finds packages without pip."""

from importlib.metadata import version

from scitex.cli.pkg import _installed_version


def test_version_comes_from_the_installed_metadata():
    # Arrange
    expected = version("click")
    # Act
    found = _installed_version("click")
    # Assert
    assert found == expected


def test_absent_package_has_no_version():
    # Arrange
    name = "no-such-distribution-at-all"
    # Act
    found = _installed_version(name)
    # Assert
    assert found is None


# EOF
