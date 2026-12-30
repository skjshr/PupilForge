"""Line-delimited MCP over stdio. Keep native code in a restartable worker."""
import json
import multiprocessing as mp
import os
import sys

from . import __version__, city_frames, scene_mode
from .tasks import available, result

VERSIONS=("2025-11-25","2025-06-18","2025-03-26","2024-11-05")
LIMIT=65536


def failure(reason):
    return dict(content=[dict(type="text",text=reason)],isError=True)


def worker(conn,backend,plate,directory,city):
    # Keep native libraries and diagnostics off the JSON-RPC channel too.
    os.dup2(sys.stderr.fileno(),sys.stdout.fileno())
    from .engine import Engine
    engine=None
    with conn:
        while True:
            try:
                request=conn.recv_bytes()
            except EOFError:
                if engine is not None:
                    engine.close()
                return
            try:
                if engine is None:
                    engine=Engine(backend,plate,city)
                output=result(engine,json.loads(request),directory)
                data=json.dumps(output,allow_nan=False).encode()
            except (ValueError,OverflowError) as exc:
                data=json.dumps(failure(str(exc)[:280])).encode()
            except Exception:
                print("Render failed. Check doctor, input and encoder.",file=sys.stderr)
                data=json.dumps(failure("Render failed. Check local CLI diagnostics.")).encode()
                if engine is not None:
                    engine.close()
                engine=None
            conn.send_bytes(data)


class Session:
    def __init__(self,backend,plate,directory,timeout=None,city=None,*,export_timeout=None):
        plate,city=scene_mode(backend,plate,city)
        self.config=(backend,plate,directory,city)
        self.timeout=(300 if city else 150) if timeout is None else timeout
        if export_timeout is not None:
            if directory is None:
                raise ValueError("--export-timeout requires --output-dir")
            # Connection.poll on POSIX takes signed 32-bit milliseconds.
            if type(export_timeout) is not int or not 1<=export_timeout<=2_147_483:
                raise ValueError("--export-timeout must be 1 to 2147483 seconds")
        self.export_timeout=self.timeout if export_timeout is None else export_timeout
        self.process=None

    def close(self):
        if self.process:
            self.conn.close()
            self.process.join(.25)
            if self.process.is_alive():
                self.process.kill()
                self.process.join()
            self.process.close()
            self.process=None

    def call(self,params):
        if self.process is None or not self.process.is_alive():
            self.close()
            ctx=mp.get_context("spawn")
            self.conn,child=ctx.Pipe()
            self.process=ctx.Process(target=worker,args=(child,*self.config),daemon=True)
            self.process.start()
            child.close()
        try:
            self.conn.send_bytes(json.dumps(params).encode())
            deadline=self.export_timeout if params.get("name")=="export" else self.timeout
            if not self.conn.poll(deadline):
                self.close()
                return failure("Render timed out. Worker reset. Try a smaller request.")
            return json.loads(self.conn.recv_bytes())
        except (EOFError,OSError,ValueError):
            self.close()
            return failure("Worker exited. Retry to rebuild the preview state.")


def response(session,message):
    if not isinstance(message,dict) or message.get("jsonrpc")!="2.0" or not isinstance(message.get("method"),str):
        return dict(jsonrpc="2.0",id=None,error=dict(code=-32600,message="Invalid request"))
    if "id" not in message:
        return None
    out=dict(jsonrpc="2.0",id=message["id"])
    method=message["method"]
    args=message.get("params",{})
    if not isinstance(args,dict):
        out["error"]=dict(code=-32602,message="Invalid params")
    elif method=="initialize":
        version=args.get("protocolVersion")
        out["result"]=dict(protocolVersion=version if version in VERSIONS else VERSIONS[0],
                           capabilities=dict(tools={}),serverInfo=dict(name="pupilforge",version=__version__))
    elif method=="ping":
        out["result"]={}
    elif method=="tools/list":
        city=session.config[3]
        out["result"]=dict(tools=available(session.config[2] is not None,city_frames(city),
                                           city=city is not None,switchable=session.config[0] in ("hip","auto","native")))
    elif method=="tools/call":
        out["result"]=session.call(args)
    else:
        out["error"]=dict(code=-32601,message="Unknown method")
    return out


def serve(backend,plate,directory,city=None,*,export_timeout=None):
    session=Session(backend,plate,directory,city=city,export_timeout=export_timeout)
    try:
        while line:=sys.stdin.buffer.readline(LIMIT+1):
            try:
                if len(line)>LIMIT:
                    while line and not line.endswith(b"\n"):
                        line=sys.stdin.buffer.readline(LIMIT+1)
                    raise ValueError("Request too long")
                reply=response(session,json.loads(line))
                if reply:
                    print(json.dumps(reply,allow_nan=False),flush=True)
            except (ValueError,RecursionError):
                print(json.dumps(dict(jsonrpc="2.0",id=None,error=dict(code=-32700,message="Invalid input"))),flush=True)
    finally:
        session.close()
