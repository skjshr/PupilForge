"""Line-delimited MCP over stdio. Keep native code in a restartable worker."""
import errno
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


def worker(conn,backend,plate,directory,city,scene=None,reference=None):
    # Keep native libraries and diagnostics off the JSON-RPC channel too.
    os.dup2(sys.stderr.fileno(),sys.stdout.fileno())
    from .engine import Engine
    engine=None
    with conn:
        while True:
            try:
                request=conn.recv_bytes()
            except (EOFError,OSError):
                break
            try:
                call=json.loads(request)
                if scene is not None:
                    from .studio import Studio
                    from .studio_api import action
                    from .tasks import response_content
                    if engine is None:
                        engine=Studio(scene,backend,reference=reference)
                    output=response_content(*action(engine,call["name"],call.get("arguments",{}),directory))
                else:
                    if engine is None:
                        engine=Engine(backend,plate,city)
                    output=result(engine,call,directory)
                data=json.dumps(output,allow_nan=False).encode()
            except (ValueError,OverflowError,RecursionError) as exc:
                data=json.dumps(failure(str(exc)[:280])).encode()
            except Exception as exc:
                # Errors can include host paths or driver logs. Give the client
                # an actionable recovery step without echoing those details.
                if isinstance(exc,MemoryError):
                    reason="Out of memory. Retry with fewer frames or a smaller height."
                elif engine is None and scene is not None:
                    reason="Scene startup failed. Check the document, HIP or PUPILFORGE_TRACER with doctor."
                elif engine is None and backend=="native":
                    reason="Native startup failed. Check PUPILFORGE_NATIVE and rebuild for this version."
                elif engine is None:
                    reason="Renderer startup failed. Run doctor with the same backend and scene."
                else:
                    reason="Render failed. Worker state reset. Check the local CLI before retrying."
                print(type(exc).__name__,reason,file=sys.stderr)
                data=json.dumps(failure(reason)).encode()
                if engine is not None:
                    engine.close()
                engine=None
            try:
                conn.send_bytes(data)
            except (EOFError,OSError):
                break
        if engine is not None:
            engine.close()


class Session:
    def __init__(self,backend,plate,directory,timeout=None,city=None,*,export_timeout=None,scene=None,reference=None):
        self.scene=scene
        self.reference=reference
        if scene is None:
            plate,city=scene_mode(backend,plate,city)
        elif plate is not None or city is not None:
            raise ValueError("Scene mode is independent of city and plate modes")
        self.config=(backend,plate,directory,city)
        self.timeout=(300 if city or scene is not None else 150) if timeout is None else timeout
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
            try:
                parent,child=ctx.Pipe()
                try:
                    process=ctx.Process(target=worker,args=(child,*self.config,self.scene,self.reference),daemon=True)
                    process.start()
                except (OSError,RuntimeError):
                    parent.close()
                    raise
                finally:
                    child.close()
            except (OSError,RuntimeError):
                return failure("Worker startup failed. Check process resources and retry.")
            self.conn,self.process=parent,process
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


def _tools(session):
    backend,_,directory,city=session.config
    if session.scene is not None:
        from .studio_api import tools
        return tools(directory is not None,session.reference is not None)
    return available(directory is not None,city_frames(city),
                     city=city is not None,switchable=backend in ("hip","auto","native"))


def response(session,message):
    if not isinstance(message,dict) or message.get("jsonrpc")!="2.0" or not isinstance(message.get("method"),str):
        return dict(jsonrpc="2.0",id=None,error=dict(code=-32600,message="Invalid request"))
    if "id" not in message:
        return None
    if type(message["id"]) not in (str,int):
        return dict(jsonrpc="2.0",id=None,error=dict(code=-32600,message="Invalid request ID"))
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
        out["result"]=dict(tools=_tools(session))
    elif method=="tools/call":
        # Reject malformed calls before starting a potentially large 3D worker.
        # The tool itself handles scene-specific constraints as tool errors.
        name=args.get("name")
        arguments=args.get("arguments",{})
        if not isinstance(name,str) or not any(t["name"]==name for t in _tools(session)):
            out["error"]=dict(code=-32602,message="Unknown tool. Check tools/list.")
        elif not isinstance(arguments,dict):
            out["error"]=dict(code=-32602,message="Expected a tool arguments object")
        else:
            out["result"]=session.call(dict(name=name,arguments=arguments))
    else:
        out["error"]=dict(code=-32601,message="Unknown method")
    return out


def serve(backend,plate,directory,city=None,*,export_timeout=None,scene=None,reference=None):
    session=Session(backend,plate,directory,city=city,export_timeout=export_timeout,scene=scene,reference=reference)
    limit=1024*1024 if scene is not None else LIMIT
    try:
        while line:=sys.stdin.buffer.readline(limit+1):
            try:
                if len(line)>limit:
                    while line and not line.endswith(b"\n"):
                        line=sys.stdin.buffer.readline(limit+1)
                    raise ValueError("Request too long")
                reply=response(session,json.loads(line))
            except (ValueError,RecursionError):
                reply=dict(jsonrpc="2.0",id=None,error=dict(code=-32700,message="Invalid input"))
            if reply:
                try:
                    print(json.dumps(reply,allow_nan=False),flush=True)
                except OSError as exc:
                    # A closed Windows pipe can report EINVAL instead of EPIPE.
                    if exc.errno!=errno.EPIPE and not (os.name=="nt" and exc.errno==errno.EINVAL):
                        raise
                    try:
                        sys.stdout.close()
                    except OSError:
                        pass  # Do not flush a disconnected client again at interpreter exit.
                    return
    finally:
        session.close()
