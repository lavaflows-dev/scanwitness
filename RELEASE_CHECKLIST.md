# Alpha release checklist

- [ ] Confirm `scanwitness` name and logo usage with Lavaflows.
- [ ] Create or verify `github.com/lavaflows/scanwitness`.
- [ ] Confirm `opensource@`, `security@`, and `conduct@lavaflows.dev` are monitored.
- [ ] Run `ruff check .` and `pytest` on supported Python versions.
- [ ] Run `python -m build` and `twine check dist/*`.
- [ ] Inspect the sample report and screenshots in a browser.
- [ ] Verify no customer scans, secrets, private URLs, or machine-specific paths.
- [ ] Review dependencies and GitHub Actions revisions.
- [ ] Confirm GitHub Sponsors or replace the funding target.
- [ ] Create `v0.1.0`, publish release notes, and keep the Alpha warning visible.
