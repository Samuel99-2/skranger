# PyPI Release Checklist

## 1. Update package metadata

1. Set the distribution name in `setup.py` (`name=`).
2. Update `skranger/_version.py`.
3. Verify `author`, `author_email`, `url`, and `project_urls` in `setup.py`.

## 2. Build source and wheel distributions

```bash
python -m pip install --upgrade pip build twine
python -m build
```

If you previously ran an in-place extension build, remove local binaries first
so they are not accidentally picked up by packaging:

```powershell
Remove-Item -Force skranger/ranger*.so, skranger/ranger*.pyd -ErrorAction SilentlyContinue
```

## 3. Validate artifacts

```bash
python -m twine check dist/*
```

## 4. Publish

Test publish first:

```bash
python -m twine upload --repository testpypi dist/*
```

Publish to PyPI:

```bash
python -m twine upload dist/*
```

## Notes

- The build now vendors ranger C++ source automatically during packaging.
- If building from a git checkout, initialize submodules first:

```bash
git submodule update --init --recursive
```
