# Contributing

Thank you for helping improve Automation Research Toolkit.

## Scope

Contributions should keep the project offline-first and deterministic. New
features should operate on captured JSON or in-memory values and should not
require an emulator, account session, network service, device bridge, or
resource-changing callback.

## Pull requests

Please include:

1. a short explanation of the invariant or failure mode being addressed;
2. focused tests for accepted and rejected evidence;
3. documentation for any new public function or fixture shape;
4. confirmation that no credentials, private runtime evidence, or proprietary
   binary material was added.

Run the local checks before opening a pull request:

```powershell
python -m pytest
python -m compileall -q src tests
```

Keep changes small enough that a reviewer can verify the evidence boundary.

