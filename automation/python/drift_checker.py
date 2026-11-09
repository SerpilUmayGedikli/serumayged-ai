from __future__ import annotations
import json, sys
from typing import Any
def classify(desired: dict[str, Any], observed: dict[str, Any]) -> dict[str, str]:
    return {k: ('NOT_DEFINED' if v is None else 'NOT_ACCESSIBLE' if k not in observed else 'COMPLIANT' if observed[k] == v else 'DRIFT_DETECTED') for k,v in desired.items()}
if __name__ == '__main__': print(json.dumps(classify({'hostname':'SGAI-LNX01','ssh':None},{'hostname':'SGAI-LNX01'}),indent=2))
