"""Exercise the host's CLI and stdio deadlines without rendering or sleeping."""
import io
import json
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, call, patch

from pupilforge.__main__ import parser, run


class ServerTimeoutTests(unittest.TestCase):
    def test_only_host_can_change_export_deadline(self):
        messages=[dict(jsonrpc="2.0",id=i,method="tools/call",
                       params=dict(name=name,arguments=dict(export_timeout=9999)))
                  for i,name in enumerate(("preview","export","optimize"))]
        data="".join(json.dumps(m)+"\n" for m in messages).encode()
        for backend,options,expected in (("cpu",[],[150,150,150]),
                                         ("native",[],[300,300,300]),
                                         ("native",["--export-timeout","3600"],[300,3600,300])):
            args=parser().parse_args(["--backend",backend,"serve","--output-dir","out",*options])
            stdin=SimpleNamespace(buffer=io.BytesIO(data))
            with self.subTest(backend=backend,options=options), patch("sys.stdin",stdin), \
                    patch("sys.stdout",io.StringIO()), patch("pupilforge.server.mp.get_context") as ctx:
                conn=Mock()
                conn.recv_bytes.return_value=b'{}'
                ctx.return_value.Pipe.return_value=(conn,Mock())
                run(vars(args))
                self.assertEqual(conn.poll.call_args_list,[call(seconds) for seconds in expected])
