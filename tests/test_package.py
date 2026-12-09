import importlib.util

import agentkit


def test_package_imports():
    assert agentkit.__spec__ is not None


def test_old_module_is_gone():
    assert importlib.util.find_spec("rn_forge.agentkit") is None
