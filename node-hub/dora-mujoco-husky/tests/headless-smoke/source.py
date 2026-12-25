import pyarrow as pa
from dora import Node
node = Node()
node.send_output("cmd_vel", pa.array([0.2, 0., 0., 0., 0., 0.1]))
