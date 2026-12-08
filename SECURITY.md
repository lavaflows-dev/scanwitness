# Security policy

## Supported versions

ScanWitness is currently alpha. Security fixes are made on the latest release.

## Reporting a vulnerability

Please do not open a public issue for a suspected vulnerability. Send a concise
report to security@lavaflows.dev with the affected version, impact, reproduction
steps, and any suggested mitigation. Do not attach proprietary point clouds.

KPI plugins execute Python code in the ScanWitness process. Configuration files
that load plugins are therefore trusted-code inputs, not a sandbox. Reports can
embed the input paths and all generated evidence; review them before sharing.

The project does not send telemetry or upload point-cloud data.
