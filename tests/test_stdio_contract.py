"""Exercise the protocol boundary without initializing the city geometry."""
import json
import os
import subprocess
import sys
import unittest
from unittest.mock import Mock, patch

from pupilforge.server import LIMIT, Session, response


def server(*args):
    return [sys.executable,"-B","-m","pupilforge",*args,"serve"]


class StdioContractTests(unittest.TestCase):
    def test_reject_invalid_calls_before_worker_start(self):
        session=Session("native",None,None,city="boulevard")
        session.call=Mock()
        for ident,params,code in (
            ([],dict(name="preview"),-32600),
            (True,dict(name="preview"),-32600),
            (2,dict(name="export"),-32602),  # no output directory
            (3,dict(name="preview",arguments=[]),-32602),
            (4,dict(name="unknown"),-32602)):
            with self.subTest(id=ident):
                answer=response(session,dict(jsonrpc="2.0",id=ident,method="tools/call",params=params))
                self.assertEqual(answer["error"]["code"],code)
                self.assertEqual(answer["id"],None if code==-32600 else ident)
        session.call.assert_not_called()
        response(session,dict(jsonrpc="2.0",id="valid",method="tools/call",
                              params=dict(name="drive_search",_meta={"hint":"client-only"})))
        session.call.assert_called_once_with(dict(name="drive_search",arguments={}))

    def test_spawn_failure_leaves_session_reusable(self):
        session=Session("cpu",None,None)
        self.addCleanup(session.close)
        parent,child,conn=Mock(),Mock(),Mock()
        conn.recv_bytes.return_value=b'{"isError":false}'
        with patch("pupilforge.server.mp.get_context") as context:
            context.return_value.Pipe.side_effect=[(parent,child),(conn,Mock())]
            context.return_value.Process.return_value.start.side_effect=[OSError("private path"),None]
            result=session.call(dict(name="preview"))
            self.assertTrue(result["isError"])
            self.assertNotIn("private path",str(result))
            parent.close.assert_called_once()
            child.close.assert_called_once()
            self.assertIsNone(session.process)
            self.assertFalse(session.call(dict(name="preview"))["isError"])

    def test_bad_line_then_missing_library_then_ping(self):
        call=dict(jsonrpc="2.0",id=1,method="tools/call",params=dict(name="preview"))
        ping=dict(jsonrpc="2.0",id="alive",method="ping")
        lines=[b"x"*(LIMIT+10),json.dumps(call).encode(),json.dumps(ping).encode()]
        proc=subprocess.run(server("--backend","native","--city","clear"),
                            input=b"\n".join(lines)+b"\n",capture_output=True,
                            env=dict(os.environ,PUPILFORGE_NATIVE=""),check=True,timeout=30)
        bad,failed,alive=map(json.loads,proc.stdout.splitlines())
        self.assertEqual(bad["error"]["code"],-32700)
        self.assertTrue(failed["result"]["isError"])
        self.assertIn("PUPILFORGE_NATIVE",failed["result"]["content"][0]["text"])
        self.assertEqual(alive,dict(jsonrpc="2.0",id="alive",result={}))

    def test_client_disconnect_during_reply(self):
        with subprocess.Popen(server("--backend","cpu"),stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE,stderr=subprocess.PIPE) as proc:
            proc.stdout.close()
            proc.stdin.write(b'{"jsonrpc":"2.0","id":1,"method":"ping"}\n')
            proc.stdin.close()
            self.assertEqual(proc.wait(15),0,proc.stderr.read()[:240])
