"""A throwaway Anytype for tests: the engine of the installed app, with its own empty home folder,
its own ports, a new account and no network. The user's Anytype and its data are never touched.
"""
import json, os, socket, subprocess, sys, tempfile, threading, time, urllib.request
from pathlib import Path

ENGINE = os.environ.get("ANYTYPE_ENGINE", "/opt/Anytype/resources/app.asar.unpacked/dist/anytypeHelper")
VERSION = "v0.51.7"  # of the engine in Anytype 0.57.7; `strings ENGINE | grep GitSummary` shows it
SOURCE = f"https://raw.githubusercontent.com/anyproto/anytype-heart/{VERSION}/"
PROTOS = ["pb/protos/changes.proto", "pb/protos/commands.proto", "pb/protos/events.proto", "pb/protos/snapshot.proto",
          "pb/protos/service/service.proto", *(f"pkg/lib/pb/model/protos/{n}.proto" for n in ("localstore", "models", "export_report"))]


def client():
    """Generate the engine's Python client once, and keep it in the cache folder."""
    cache = Path(os.environ.get("XDG_CACHE_HOME") or "~/.cache").expanduser() / "second-brain-tests" / VERSION
    if not (cache / "done").exists():
        for name in PROTOS:
            target = cache / "proto" / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with urllib.request.urlopen(SOURCE + name, timeout=30) as r:
                target.write_bytes(r.read())
        (cache / "py").mkdir(exist_ok=True)
        subprocess.run([sys.executable, "-W", "ignore", "-m", "grpc_tools.protoc", f"-I{cache}/proto", f"--python_out={cache}/py",
                        f"--grpc_python_out={cache}/py", *PROTOS], check=True, capture_output=True)
        (cache / "done").touch()
    sys.path.insert(0, str(cache / "py"))


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Engine:
    def __init__(self):
        client()
        import grpc
        from pb.protos import commands_pb2
        from pb.protos.service import service_pb2_grpc
        self.rpc = commands_pb2.Rpc
        self.home = tempfile.TemporaryDirectory(prefix="anytype-test-", ignore_cleanup_errors=True)
        folder, one, two, api = self.home.name, free_port(), free_port(), free_port()
        self.log = open(f"{folder}/log", "w")
        self.process = subprocess.Popen([ENGINE, f"127.0.0.1:{one}", f"127.0.0.1:{two}"], cwd=folder, stdout=self.log, stderr=self.log,
                                        env={"HOME": folder, "PATH": "/usr/bin:/bin", "ANYTYPE_API_DISABLE_RATE_LIMIT": "1"})
        try:
            channel = grpc.insecure_channel(f"127.0.0.1:{one}")
            grpc.channel_ready_future(channel).result(20)
            self.service, self.token = service_pb2_grpc.ClientCommandsStub(channel), []
            self.call("InitialSetParameters", self.rpc.Initial.SetParameters.Request(platform="test", version="0", workdir=folder))
            words = self.call("WalletCreate", self.rpc.Wallet.Create.Request(rootPath=folder)).mnemonic
            token = self.call("WalletCreateSession", self.rpc.Wallet.CreateSession.Request(mnemonic=words)).token
            self.token = [("token", token)]
            self.call("AccountCreate", self.rpc.Account.Create.Request(
                name="Test", storePath=folder, networkMode=1, disableLocalNetworkSync=True, jsonApiListenAddr=f"127.0.0.1:{api}"))
            self.url, self.events = f"http://127.0.0.1:{api}", []
            stream = self.service.ListenSessionEvents(commands_pb2.StreamRequest(token=token))
            threading.Thread(target=self.listen, args=(stream,), daemon=True).start()
            for _ in range(100):
                try:
                    socket.create_connection(("127.0.0.1", api), 1).close()
                    break
                except OSError:
                    time.sleep(0.1)
        except BaseException:
            self.close()
            raise

    def listen(self, stream):
        try:
            for event in stream:
                self.events += event.messages
        except Exception:
            pass  # the engine was stopped

    def call(self, name, request):
        reply = getattr(self.service, name)(request, metadata=self.token, timeout=60)
        if reply.error.code:
            raise RuntimeError(f"{name}: {reply.error.description}")
        return reply

    def new_space(self, name):
        request = self.rpc.Workspace.Create.Request()
        request.details.fields["name"].string_value = name
        return self.call("WorkspaceCreate", request).spaceId

    def approve(self, spaces, write=True):
        """What the user does in Anytype's window: choose spaces, press Allow, read the code."""
        for _ in range(50):
            asked = [m for m in self.events if m.WhichOneof("value") == "accountLinkApprovalRequest"]
            if asked:
                break
            time.sleep(0.1)
        who = asked[-1].accountLinkApprovalRequest.clientInfo
        request = self.rpc.Account.LocalLink.ApproveChallenge.Request(processPath=who.processPath, origin=who.origin, allow=True)
        request.grant.spaceIds.extend(spaces)
        request.grant.perm = 1 if write else 0
        return who.name, self.call("AccountLocalLinkApproveChallenge", request).challenge

    def close(self):
        self.process.terminate()
        self.process.wait(15)
        self.log.close()
        self.home.cleanup()
