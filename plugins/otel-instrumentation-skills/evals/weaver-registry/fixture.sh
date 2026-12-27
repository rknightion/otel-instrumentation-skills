#!/bin/bash
set -euo pipefail
uv run --no-project --no-config --script - <<'OTEL_FIXTURE'
# /// script
# requires-python = ">=3.15"
# dependencies = []
# ///
from pathlib import Path
import json
files = json.loads('{"checkout.yaml": "groups:\\n  - id: registry.acme.checkout\\n    type: attribute_group\\n    brief: Checkout attributes for Acme services\\n    attributes:\\n      - id: http.request.method\\n        type: string\\n        brief: HTTP request method used for checkout calls\\n        examples: [\\"POST\\"]\\n      - id: db.system.name\\n        type: string\\n        brief: Database engine backing checkout orders\\n        examples: [\\"postgresql\\"]\\n      - id: checkout.cart.tier\\n        type: string\\n        brief: Commercial tier of the checkout cart\\n        examples: [\\"standard\\", \\"enterprise\\"]\\n", "ci-notes.md": "Planned CI gate runs `weaver registry check` using `otel/weaver:v0.30.0` against this directory.\\nNo baseline diff check or seeded negative test is wired yet.\\nFixture only; no Weaver binary is available in this read-only eval.\\n", "registry_manifest.yaml": "name: acme_checkout\\ndescription: Custom checkout telemetry conventions\\nsemconv_version: 0.1.0\\nschema_base_url: https://example.com/schemas/\\ndependencies:\\n  - name: otel\\n    archive: https://github.com/open-telemetry/semantic-conventions/archive/refs/tags/v1.46.0.zip[model]\\n"}')
for name, text in files.items():
    Path(name).write_text(text)
OTEL_FIXTURE
