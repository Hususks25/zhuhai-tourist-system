"""
scripts/launch.py —— 一键启动器（后端 + 前端）

设计说明
--------
1. 不能用纯批处理：.bat 里的中文按 UTF-8 保存，而 Windows 批处理按系统 ANSI(GBK) 解析，
   中文会被打散导致命令行断裂（实测报 'exist' 不是内部或外部命令）。
2. 不能只靠 PATH 找 Node：Node 可能装在 C:\\Program Files\\nodejs 但该目录没进 PATH。
   双击运行时的 PATH 与开发终端里的 PATH 常常不一致，因此这里主动扫描常见安装位置。

用法：
    python scripts/launch.py            正常启动
    python scripts/launch.py --check    只做环境自检，不启动任何服务
"""
import os
import shutil
import socket
import subprocess
import sys
import time
import webbrowser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND_DIR = os.path.join(ROOT, "backend")
FRONTEND_DIR = os.path.join(ROOT, "fronted")
ENV_FILE = os.path.join(FRONTEND_DIR, ".env.local")
API_BASE = "http://localhost:8000/api"
BACKEND_PORT = 8000
FRONTEND_PORT = 5180
MIN_NODE_MAJOR = 18


def log(msg=""):
    print(msg, flush=True)


def port_open(port, host="127.0.0.1", timeout=0.4):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(timeout)
    try:
        return s.connect_ex((host, port)) == 0
    finally:
        s.close()


def python_candidates():
    """候选 Python 解释器：当前解释器优先，其次 PATH，最后扫常见安装目录"""
    out = []

    def add(p):
        if not p or not os.path.isfile(p):
            return
        k = os.path.normcase(os.path.normpath(p))
        if k in {os.path.normcase(os.path.normpath(x)) for x in out}:
            return
        out.append(p)

    add(sys.executable)
    for n in ("python", "python3"):
        add(shutil.which(n))
    roots = [
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Python"),
        os.environ.get("ProgramFiles", ""),
        "C:\\",
    ]
    for root in roots:
        if not root or not os.path.isdir(root):
            continue
        try:
            names = sorted(os.listdir(root), reverse=True)
        except OSError:
            continue
        for d in names:
            if d.lower().startswith("python"):
                add(os.path.join(root, d, "python.exe"))
    return out


def find_backend_python():
    """
    优先选「已经装好后端依赖」的解释器，避免在用户机器上重复 pip install。
    返回 (解释器路径, 是否已具备依赖)。
    """
    probe = "import fastapi, uvicorn, sqlalchemy, pymysql"
    for p in python_candidates():
        try:
            r = subprocess.run([p, "-c", probe],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               timeout=25)
            if r.returncode == 0:
                return p, True
        except Exception:
            continue
    return sys.executable, False


def node_search_paths():
    """Node 可能出现的目录，按优先级排列"""
    cands = []
    n = shutil.which("node")
    if n:
        cands.append(os.path.dirname(n))
    for env_key, sub in (
        ("ProgramFiles", "nodejs"),
        ("ProgramFiles(x86)", "nodejs"),
        ("LOCALAPPDATA", os.path.join("Programs", "nodejs")),
    ):
        base = os.environ.get(env_key)
        if base:
            cands.append(os.path.join(base, sub))
    cands += [r"C:\nodejs", r"C:\Program Files\nodejs",
              r"C:\Program Files (x86)\nodejs"]
    nvm_sym = os.environ.get("NVM_SYMLINK")
    if nvm_sym:
        cands.append(nvm_sym)

    seen, out = set(), []
    for c in cands:
        if not c:
            continue
        key = os.path.normcase(os.path.normpath(c))
        if key in seen:
            continue
        seen.add(key)
        out.append(c)
    return out


def find_node():
    """返回 (node_dir, npm_path, node_version)；找不到返回三个 None"""
    for d in node_search_paths():
        node_exe = os.path.join(d, "node.exe")
        if not os.path.isfile(node_exe):
            continue
        npm_path = None
        for name in ("npm.cmd", "npm.CMD", "npm"):
            p = os.path.join(d, name)
            if os.path.isfile(p):
                npm_path = p
                break
        if not npm_path:
            npm_path = shutil.which("npm")
        ver = None
        try:
            r = subprocess.run([node_exe, "-v"], capture_output=True, text=True, timeout=8)
            if r.returncode == 0:
                ver = r.stdout.strip()
        except Exception:
            pass
        return d, npm_path, ver
    return None, None, None


def node_major(ver):
    if not ver:
        return None
    try:
        return int(ver.lstrip("vV").split(".")[0])
    except Exception:
        return None


def child_env(node_dir):
    """把 node 目录补进子进程 PATH，避免 npm 脚本内部找不到 node"""
    env = os.environ.copy()
    if node_dir and node_dir not in env.get("PATH", ""):
        env["PATH"] = node_dir + os.pathsep + env.get("PATH", "")
    return env


def ensure_env_file():
    if os.path.exists(ENV_FILE):
        log("  [1/5] fronted/.env.local 已存在，跳过")
        return
    with open(ENV_FILE, "w", encoding="utf-8", newline="\n") as f:
        f.write(f"VITE_API_BASE={API_BASE}\n")
    log(f"  [1/5] 已生成 fronted/.env.local -> {API_BASE}")


def check_backend_deps(py, node_dir, auto_install=True):
    probe = "import fastapi, uvicorn, sqlalchemy, pymysql"
    r = subprocess.run([py, "-c", probe],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if r.returncode == 0:
        log("  [2/5] 后端依赖齐全")
        return True

    log("  [2/5] 当前 Python 缺少后端依赖，正在安装 requirements.txt ...")
    log(f"        解释器：{py}")
    if not auto_install:
        return False
    r = subprocess.run([py, "-m", "pip", "install", "-r", "requirements.txt"],
                       cwd=BACKEND_DIR, env=child_env(node_dir))
    if r.returncode != 0:
        log("  [X] pip 安装失败。可手动执行：")
        log(f'      "{py}" -m pip install -r backend\\requirements.txt')
        return False
    log("        安装完成")
    return True


def start_backend(py, node_dir):
    log(f"  [3/5] 启动后端 http://127.0.0.1:{BACKEND_PORT}/docs")
    cmd = [py, "-m", "uvicorn", "app.main:app",
           "--host", "127.0.0.1", "--port", str(BACKEND_PORT)]
    flags = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
    return subprocess.Popen(cmd, cwd=BACKEND_DIR, env=child_env(node_dir),
                            creationflags=flags)


def wait_backend(tries=25):
    for _ in range(tries):
        if port_open(BACKEND_PORT):
            log("        后端已就绪")
            return True
        time.sleep(1)
    log("  [X] 后端 25 秒内未就绪")
    log("      常见原因：MySQL 未启动 / backend/app/config/settings.py 账号密码不对")
    return False


def ensure_frontend_deps(npm_path, node_dir):
    if os.path.isdir(os.path.join(FRONTEND_DIR, "node_modules")):
        log("  [4/5] 前端依赖已安装，跳过")
        return True
    log("  [4/5] 首次运行，安装前端依赖（约 1-3 分钟）...")
    r = subprocess.run([npm_path, "install"], cwd=FRONTEND_DIR, env=child_env(node_dir))
    if r.returncode != 0:
        log("  [X] npm install 失败，请检查网络或 npm 源")
        return False
    log("        安装完成")
    return True


def start_frontend(npm_path, node_dir):
    log(f"  [5/5] 启动前端 http://localhost:{FRONTEND_PORT}")
    cmd = [npm_path, "run", "dev"]
    flags = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
    return subprocess.Popen(cmd, cwd=FRONTEND_DIR, env=child_env(node_dir),
                            creationflags=flags)


def banner():
    log()
    log("  ============================================================")
    log("   珠海文旅服务与游客评价数据系统 · 一键启动")
    log("   （后端 FastAPI + 前端 Vite）")
    log("  ============================================================")
    log()


def main():
    check_only = "--check" in sys.argv
    banner()

    if sys.version_info < (3, 10):
        log(f"  [X] Python 版本过低：{sys.version.split()[0]}，需 3.10+")
        return 1
    log(f"  Python : {sys.version.split()[0]}  ({sys.executable})")

    node_dir, npm_path, node_ver = find_node()
    if not node_dir:
        log("  [X] 未找到 Node.js")
        log("      已搜索以下位置，均未发现 node.exe：")
        for d in node_search_paths():
            log(f"        - {d}")
        log("      请安装 Node.js 18+：https://nodejs.org/")
        log("      若已安装，请把安装目录（如 C:\\Program Files\\nodejs）加入系统 PATH。")
        return 1

    log(f"  Node   : {node_ver or '未知版本'}  ({node_dir})")
    log(f"  npm    : {npm_path}")

    major = node_major(node_ver)
    if major is not None and major < MIN_NODE_MAJOR:
        log(f"  ! Node 版本低于 {MIN_NODE_MAJOR}，Vite 6 可能无法运行，建议升级")

    backend_py, has_deps = find_backend_python()
    if os.path.normcase(backend_py) != os.path.normcase(sys.executable):
        log(f"  Python(后端): {backend_py}")
        log(f"        （已自动选用依赖更完整的解释器）")
    if not has_deps:
        log("  ! 未找到已装好后端依赖的 Python，启动时将自动安装")
    if not npm_path:
        log("  [X] 已找到 node.exe 但未找到 npm，请重新安装 Node.js")
        return 1

    if port_open(BACKEND_PORT):
        log(f"  ! 端口 {BACKEND_PORT} 已被占用，后端可能已在运行")
    if port_open(FRONTEND_PORT):
        log(f"  ! 端口 {FRONTEND_PORT} 已被占用，前端可能已在运行")
    log()

    if check_only:
        log("  环境自检通过（--check 模式，未启动服务）")
        if has_deps:
            log(f"  后端将使用：{backend_py}（依赖已就绪）")
        else:
            log(f"  ! 后端将使用：{backend_py}")
            log("    该解释器缺少依赖，正式启动时会自动 pip install")
        return 0

    ensure_env_file()

    if not check_backend_deps(backend_py, node_dir):
        return 1

    start_backend(backend_py, node_dir)
    if not wait_backend():
        return 1

    if not ensure_frontend_deps(npm_path, node_dir):
        return 1

    start_frontend(npm_path, node_dir)
    time.sleep(6)
    webbrowser.open(f"http://localhost:{FRONTEND_PORT}")

    log()
    log("  ============================================================")
    log("   启动完成")
    log("  ------------------------------------------------------------")
    log(f"   前端大屏   http://localhost:{FRONTEND_PORT}")
    log(f"   后端文档   http://127.0.0.1:{BACKEND_PORT}/docs")
    log("  ------------------------------------------------------------")
    log("   关闭两个新弹出的命令行窗口即可停止服务")
    log("  ============================================================")
    return 0


if __name__ == "__main__":
    sys.exit(main())
