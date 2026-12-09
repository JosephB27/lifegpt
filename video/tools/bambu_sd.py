"""List or fetch files from the Bambu printer's SD card over its local FTPS (implicit TLS, port 990).
Home network only. The access code is read from Bambu Studio's own settings on this Mac.

    python3 video/tools/bambu_sd.py ls /timelapse
    python3 video/tools/bambu_sd.py get video/footage/timelapse /timelapse/<file> [...]
"""
import ftplib, json, os, socket, ssl, sys
conf = os.path.expanduser("~/Library/Application Support/BambuStudio/BambuStudio.conf")
t = open(conf).read()
try: c = json.loads(t)
except Exception: c = json.loads(t[:t.rfind('}') + 1])
serial, code = next(iter(c["access_code"].items()))


def find_printer():
    """The printer's address: $BAMBU_HOST, or whatever on this network answers on the FTPS port."""
    if os.environ.get("BAMBU_HOST"):
        return os.environ["BAMBU_HOST"]
    import concurrent.futures, subprocess
    me = subprocess.run(["ipconfig", "getifaddr", "en0"], capture_output=True, text=True).stdout.strip()
    base = me.rsplit(".", 1)[0]
    def probe(n):
        s = socket.socket(); s.settimeout(0.4)
        try:
            s.connect((f"{base}.{n}", 990)); return f"{base}.{n}"
        except OSError:
            return None
        finally:
            s.close()
    with concurrent.futures.ThreadPoolExecutor(64) as ex:
        hits = [h for h in ex.map(probe, range(1, 255)) if h]
    if not hits:
        sys.exit("No printer found on this network (nothing answers on port 990). Are you on the home Wi-Fi?")
    return hits[0]


HOST = find_printer()

class ImplicitTLS(ftplib.FTP_TLS):
    def connect(self, host="", port=0, timeout=-999, source_address=None):
        self.host, self.port = host or self.host, port or self.port
        self.timeout = timeout if timeout != -999 else self.timeout
        raw = socket.create_connection((self.host, self.port), self.timeout)
        self.af = raw.family
        self.sock = self.context.wrap_socket(raw, server_hostname=self.host)
        self.file = self.sock.makefile("r", encoding=self.encoding)
        self.welcome = self.getresp()
        return self.welcome
    def ntransfercmd(self, cmd, rest=None):
        conn, size = ftplib.FTP.ntransfercmd(self, cmd, rest)
        if self._prot_p:
            conn = self.context.wrap_socket(conn, server_hostname=self.host, session=self.sock.session)   # the printer wants the control session reused
        return conn, size

ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
ftp = ImplicitTLS(context=ctx, timeout=30)
ftp.connect(HOST, 990); ftp.login("bblp", code); ftp.prot_p()
if sys.argv[1] == "ls":
    for d in sys.argv[2:]:
        print("==", d)
        try:
            lines = []; ftp.retrlines("LIST " + d, lines.append)
            for ln in lines: print("  ", ln)
        except Exception as e:
            print("   (", e, ")")
elif sys.argv[1] == "get":
    dest = sys.argv[2]
    os.makedirs(dest, exist_ok=True)
    for path in sys.argv[3:]:
        out = os.path.join(dest, os.path.basename(path))
        size = ftp.size(path)
        if os.path.exists(out) and os.path.getsize(out) == size:
            print("have", out); continue
        with open(out, "wb") as f:
            ftp.retrbinary("RETR " + path, f.write, 1 << 16)
        print("got ", out, os.path.getsize(out), "of", size)
ftp.quit()
