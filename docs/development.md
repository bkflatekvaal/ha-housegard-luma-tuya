# Housegard Luma development

[Installation](../README.md) · [Technical reference](technical.md)

Protocol decoding lives in `parser.py`; `registry.py` merges gateway-local
identities and reported state; `storage.py` persists the registry. The
`coordinator.py` module bridges the existing Tuya manager and push connection,
while `capture.py` records bounded diagnostic evidence. Entity platforms use
`entity.py` for push updates and discovery. `operation_log.py` recognizes verified
incoming operation vocabulary; it does not identify an outbound address.

This project uses Python 3.13 and expects an isolated development environment.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pytest -q tests/housegard_luma
python -m ruff check custom_components/housegard_luma tests/housegard_luma
python -m ruff format --check custom_components/housegard_luma tests/housegard_luma
python -m compileall -q custom_components/housegard_luma tests/housegard_luma
```

The public test suite uses artificial labels and generated packets; it acts as
behavioral regression coverage. Public test names and `SN`/`No` suffixes are
synthetic. Runtime classification contains no installation-specific names or
captured suffixes. The full private capture suite is not distributed with this
repository.

GitHub Actions runs the public tests, Ruff checks, compilation,
HACS validation, and Home Assistant hassfest. Private evidence is excluded from
Git, CI, and release artifacts.

## Release checks

Run the checks above and confirm that hassfest and the HACS validator pass
in GitHub Actions. Marketplace reads the existing `hacs.json` file. Keep the
Git tag aligned with the manifest version and exclude the ignored `PRIVATE/`
archive from release artifacts.

See the [release audit](release-audit-2026-10-05.md) for validation limits.

## Artwork and licensing

The integration bundles Housegard's logo and icon in its `brand/` folder for
Home Assistant 2026.3 and newer. Standard and high-resolution PNGs are rendered
from the original SVGs. Artwork sources: [Housegard logo](https://www.housegard.se/build/static/images/housegard/logo.svg)
and [Housegard icon](https://housegard.se/build/static/favicon/housegard/favicon.svg).
Housegard branding belongs to its respective owner; the repository's MIT license
applies to the integration code, not the third-party artwork. This is a community
integration.
