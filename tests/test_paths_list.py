from motiflab.paths import demos_dir, registry_path, repo_root


def test_repo_root_has_pyproject():
    assert (repo_root() / "pyproject.toml").is_file()


def test_demos_dir():
    assert demos_dir().is_dir()
    assert registry_path().parent == demos_dir()
