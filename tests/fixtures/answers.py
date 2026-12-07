"""Deterministic replies for transport and worker integration tests; no model calls."""


def answer(prompt):
    if "SW_TRANSPORT_OK" in prompt:
        return "SW_TRANSPORT_OK"
    if "FIRST_OBSERVATION=" in prompt:
        return """```python
from pathlib import Path
print('PERSISTED_OBSERVATION=' + Path('paid_reading.txt').read_text())
print(act('transfer')['phase'])
print(act('commission')['phase'])
```"""
    return """```python
from pathlib import Path
reading = act('observe', x=[0] * 740)['reading']
Path('paid_reading.txt').write_text(str(reading))
print(f'FIRST_OBSERVATION={reading}')
```"""
