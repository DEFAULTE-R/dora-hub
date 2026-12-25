import math
import pyarrow as pa
from dora import Node
node = Node()
received = {}
for event in node:
    if event["type"] == "INPUT":
        name = event["id"]
        array = event["value"]
        assert array.type == pa.float64(), array.type
        values = array.to_pylist()
        assert len(values) == 3 and all(math.isfinite(v) for v in values), values
        received[name] = values
        if set(received) == {"position", "velocity"}:
            break
assert set(received) == {"position", "velocity"}, received
print("VERIFIED_HUSKY_OUTPUT", received, flush=True)
