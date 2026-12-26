"""Thin wrappers around the hdfs, hadoop, hbase and hive command line tools."""
import configparser
import glob
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class CommandError(RuntimeError):
    pass


# On Windows, hive.cmd and hbase.cmd often exit with code 0 even when the job failed,
# so the output is checked as well as the exit code.
FAILURE_PATTERNS = [re.compile(p, re.M) for p in (
    r"^FAILED:.*$", r".*Job \S+ failed with state.*$", r"^Job failed as tasks failed.*$")]


def quote(arg):
    """Quote for Windows batch files, which split unquoted arguments on = , ;"""
    arg = str(arg)
    if os.name == "nt":
        return '"%s"' % arg if any(c in arg for c in ' =,;&|<>^()') else arg
    return arg


class Cluster:
    def __init__(self, config_path):
        cfg = configparser.ConfigParser(interpolation=None)
        if not cfg.read(config_path, encoding="utf-8"):
            raise CommandError("Config file not found: %s" % config_path)
        self.cfg = cfg
        self.base = cfg["paths"]["hdfs_base"].rstrip("/")
        self.python = (cfg["paths"]["task_python"] or sys.executable).replace("\\", "/")
        self.log_file = None
        self._fs = None

    def exe(self, name):
        configured = self.cfg["commands"][name]
        found = shutil.which(configured)
        if not found:
            raise CommandError("'%s' not found. Set [commands] %s in config.ini" % (configured, name))
        return found

    def run(self, tool, args, check=True, on_line=None, cwd=None):
        """Run a tool, stream its output to the log, return (code, output, seconds)."""
        argv = [self.exe(tool)] + [str(a) for a in args]
        if os.name == "nt":
            command = " ".join(['"%s"' % argv[0]] + [quote(a) for a in argv[1:]])
        else:
            command = argv
        lines = []
        start = time.perf_counter()
        proc = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                stdin=subprocess.DEVNULL, text=True, errors="replace",
                                cwd=cwd or str(ROOT))
        for line in proc.stdout:
            lines.append(line)
            if on_line:
                on_line(line)
        proc.wait()
        seconds = time.perf_counter() - start
        output = "".join(lines)
        if self.log_file:
            with open(self.log_file, "a", encoding="utf-8") as log:
                log.write("\n$ %s %s\n%s[exit %d, %.2fs]\n"
                          % (tool, " ".join(argv[1:]), output, proc.returncode, seconds))
        problem = self.failure_in(output)
        if check and (proc.returncode != 0 or problem):
            tail = "".join(lines[-15:])
            raise CommandError("%s %s failed (exit %d%s). Last output:\n%s\nFull log: %s"
                               % (tool, " ".join(argv[1:3]), proc.returncode,
                                  ", " + problem if problem else "", tail, self.log_file))
        return proc.returncode, output, seconds

    @staticmethod
    def failure_in(output):
        """First line of the output that reports a failed Hive statement or MapReduce job."""
        for pattern in FAILURE_PATTERNS:
            found = pattern.search(output)
            if found:
                return found.group(0).strip()[:200]
        return None

    def hbase_extra_jars(self):
        """Jars that HBase MapReduce tasks need but Hadoop 3 does not provide (commons-lang 2)."""
        configured = self.cfg["paths"].get("hbase_extra_jars", "").strip()
        if configured:
            return [Path(j.strip()).resolve().as_uri() for j in configured.split(",") if j.strip()]
        homes = []
        if os.environ.get("HBASE_HOME"):
            homes.append(Path(os.environ["HBASE_HOME"]))
        exe = shutil.which(self.cfg["commands"]["hbase"])
        if exe:
            homes.append(Path(exe).resolve().parent.parent)
        for home in homes:
            hits = sorted(glob.glob(str(home / "lib" / "commons-lang-2*.jar")))
            if hits:
                return [Path(hits[0]).resolve().as_uri()]
        raise CommandError("commons-lang-2.x jar not found under HBASE_HOME/lib. "
                           "Set [paths] hbase_extra_jars in config.ini to its full path.")

    # ---------- HDFS ----------
    @property
    def fs(self):
        """Default filesystem URI, e.g. hdfs://localhost:9000"""
        if self._fs is None:
            out = self.run("hdfs", ["getconf", "-confKey", "fs.defaultFS"])[1]
            uris = [l.strip() for l in out.splitlines() if "://" in l and " " not in l.strip()]
            if not uris:
                raise CommandError("Could not read fs.defaultFS from hdfs getconf:\n" + out)
            self._fs = uris[-1].rstrip("/")
        return self._fs

    def uri(self, path):
        return self.fs + path

    def dfs(self, *args, check=True):
        return self.run("hdfs", ["dfs"] + list(args), check=check)

    def size(self, path):
        """Bytes stored under an HDFS path (one replica), or None if missing."""
        code, out, _ = self.dfs("-du", "-s", self.uri(path), check=False)
        if code == 0:
            for line in out.splitlines():
                first = line.split()[0] if line.split() else ""
                if first.isdigit():
                    return int(first)
        return None

    def getmerge(self, path, local):
        self.dfs("-getmerge", self.uri(path), Path(local).as_posix())
        crc = Path(local).parent / (".%s.crc" % Path(local).name)
        if crc.exists():
            crc.unlink()

    # ---------- Hadoop Streaming ----------
    def streaming_jar(self):
        jar = self.cfg["paths"]["streaming_jar"]
        if not jar:
            home = os.environ.get("HADOOP_HOME", "")
            hits = glob.glob(os.path.join(home, "share", "hadoop", "tools", "lib", "hadoop-streaming-*.jar"))
            jar = hits[0] if hits else ""
        if not jar or not os.path.exists(jar):
            raise CommandError("Hadoop streaming jar not found. Set [paths] streaming_jar in config.ini")
        return Path(jar).as_posix()

    def streaming(self, source, target, mapper, reducer=None):
        self.dfs("-rm", "-r", "-f", self.uri(target))
        task = lambda script: "%s %s" % (self.python, (ROOT / "mapreduce" / script).as_posix())
        args = ["jar", self.streaming_jar()]
        if reducer is None:
            args += ["-D", "mapreduce.job.reduces=0"]
        args += ["-input", self.uri(source), "-output", self.uri(target), "-mapper", task(mapper)]
        if reducer:
            args += ["-reducer", task(reducer)]
        return self.run("hadoop", args)

    # ---------- Hive ----------
    def hive_file(self, path, check=True, on_line=None):
        path = Path(path).as_posix()
        if self.cfg["commands"]["hive_mode"] == "beeline":
            args = ["-u", self.cfg["commands"]["beeline_url"]]
            if self.cfg["commands"]["beeline_user"]:
                args += ["-n", self.cfg["commands"]["beeline_user"]]
            return self.run("beeline", args + ["-f", path], check=check, on_line=on_line)
        return self.run("hive", ["-f", path], check=check, on_line=on_line,
                        cwd=self.cfg["commands"].get("hive_workdir") or None)

    # ---------- HBase ----------
    def hbase_shell(self, script_path, check=True):
        code, out, secs = self.run("hbase", ["shell", Path(script_path).as_posix()], check=check)
        errors = [l for l in out.splitlines() if l.startswith("ERROR")]
        if check and errors:
            raise CommandError("HBase shell reported: %s\nFull log: %s" % (errors[0], self.log_file))
        return code, out, secs
