# cpython-tests — AI 开发助手指令

## 项目定位

CPython 分层冒烟测试套件，用于验证 **MangoCore**（`#![no_std]` Rust 内核，riscv64/loongarch64）上的 musl-linked CPython 移植。**拉下来就能跑，零硬编码路径依赖。**

- 上游内核项目：https://github.com/Mango-Iced-Americano/MangoCore
- 测试在 MangoCore QEMU 虚拟机内以及任何 musl CPython 环境均可运行

## 项目结构

```
cpython_testcode.sh       # 总入口：兼容性测试
run_cpython.sh            # 环境检测：自动发现 musl loader / python3 / 架构
setup.sh                  # 环境诊断 + 可选依赖下载
compat/                   # 兼容性测试（L1–L8）
compat/runner.py           #   统一运行器
bench/                    # 微基准测试（纯 stdlib）
bench/bench_runner.py     #   基准测试运行器
bench/bm_*.py             #   独立 benchmark（每个暴露 benchmark() 函数）
deps/                     # 可选纯 Python 依赖（架构无关）
```

## 测试分层

### 兼容性测试 (compat/)

| 层级 | 文件 | 测试内容 | 语言 |
|------|------|----------|------|
| L1 | `L1_binary.sh` | 二进制完整性（python3、musl loader、encodings、CA 证书、.so 库） | shell |
| L2 | `L2_startup.sh` | 最小启动（`--version`、退出码、`sys`/`encodings` 导入、路径发现） | shell |
| L3 | `L3_language.py` | 核心语言特性（算术、字符串、列表、字典、推导式、异常、闭包、生成器、itertools、dataclasses、collections 等） | Python |
| L4 | `L4_stdlib.py` | 标准库模块（os、time、math、json、re、random、hashlib、zlib、select、tempfile、pathlib、struct、sqlite3、pickle、array、bisect、heapq、statistics 等） | Python |
| L5 | `L5_filesystem.py` | 文件系统语义（O_CREAT/O_TRUNC/O_APPEND、重命名、软链接、stat/lstat、ftruncate、fsync、先 unlink 再读、大文件读写、seek/tell） | Python |
| L6 | `L6_thread.py` | 线程（start/join、锁竞争、Queue、多线程计数器、daemon、Event、Condition） | Python |
| L7 | `L7_subprocess.py` | 子进程（capture_output、PIPE 通信、退出码、stderr、busybox） | Python |
| L8 | `L8_network.py` | 网络（socket create/close、socketpair、DNS、TCP HTTP、HTTPS with SSL） | Python |

### 基准测试 (bench/)

参考 [python/performance](https://github.com/python/performance)（pyperformance 的前身，纯 stdlib），涵盖：浮点计算、大整数、JSON、正则、调度模拟、线性代数、分形等。

运行方式：`python3 bench/bench_runner.py` 或 `python3 bench/bench_runner.py bm_nbody bm_float`

## 参考项目

| 参考 | 地址 | 我们怎么用 |
|------|------|-----------|
| CPython 测试套件 | https://github.com/python/cpython (Lib/test/) | 参考 PGO_TESTS 列表选择覆盖哪些模块 |
| PGO_TESTS | https://github.com/python/cpython/blob/main/Lib/test/libregrtest/pgo.py | 43 个核心测试 → 映射到我们的 L3/L4 |
| python/performance | https://github.com/python/performance (archived) | 独立的 bm_*.py 文件 → bench/ |
| pyperformance | https://github.com/python/pyperformance | 完整版（太重量级，我们不做） |

## 运行方式

```bash
./cpython_testcode.sh              # 运行所有兼容性测试
python3 compat/runner.py            # 同上（Python 运行器）
python3 compat/runner.py L3 L4 L5  # 运行指定层级
python3 -m bench.bench_runner       # 运行所有基准测试

. ./run_cpython.sh
./run_cpython.sh --exec compat/L3_language.py   # 通过 musl loader 运行单个测试
```

`cpython_testcode.sh` 的流程：
1. `cd` 到脚本所在目录
2. source `run_cpython.sh` 加载环境
3. 调用 `compat/runner.py` 按序运行 L1→L8
4. 输出格式：`[CPYTHON L1] binary integrity — PASS/FAIL`（彩色）
5. 任何层级失败不中止后续

## 环境变量

| 变量 | 默认值 | 说明 |
|------|--------|------|
| CPYTHON_ROOT | 自动检测 | CPython 安装根目录（优先级：env > 脚本同目录（含 usr/bin/python3） > /tools/tests/cpython > 脚本目录） |
| CPYTHON_LD | 自动检测 | musl 动态链接器路径（自动搜索 lib/ 和系统路径） |
| CPYTHON_PY | 自动检测 | python3 二进制路径 |
| CPYTHON_L8_REQUIRE_NET | 未设置 | `1` 时 L8 网络测试从 SKIP 变 FAIL |
| CPYTHON_MUSL_LOADER / MUSL_LOADER | 自动检测 | 指定 musl 动态链接器（L7-SUBPROC 用） |
| CPYTHON_PYTHON | 自动检测 | 指定 python3 二进制（L7-SUBPROC 用） |
| CPYTHON_TEST_TMPDIR | 自动选择 | L7 文件系统测试工作目录候选 |

由 run_cpython.sh 设置的环境：
- CPYTHON_PY CPYTHON_LD CPYTHON_ROOT
- PYTHONHOME PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1
- LANG=C.UTF-8 LC_ALL=C.UTF-8
- SSL_CERT_FILE（自动发现）

## 架构要点

### musl 加载器检测
- run_cpython.sh 按顺序检测：$CPYTHON_ROOT/lib/ → 系统 /lib/ /usr/lib/ 下的 ld-musl-*.so.1
- 如果没找到 musl loader，退化到直接用 python3（适用于常规 Linux）
- L8-SUBPROC 有独立的 musl loader 检测逻辑（find_musl_loader()），兜底能力更强

### 纯 Python 包 = 架构无关
- deps/ 目录只放纯 Python 包（.py 文件），在 rv64 和 la64 上通用
- 需要 C 扩展的包不在此方案内
- 如果 setup.sh 下载依赖失败，相关测试 SKIP 而非 FAIL

### L9 的 SKIP 机制
- 需要外网连接的测试（DNS、TCP HTTP、HTTPS）失败时抛出 SkipTest
- CPYTHON_L8_REQUIRE_NET=1 让 SKIP 变 FAIL
- TCP HTTP 成功后才会尝试 HTTPS（有状态依赖）

### L7 测试隔离
- 每个运行创建 PID 索引临时目录，结束后 shutil.rmtree 清理
- make_base_dir() 自动选择可写路径

### 测试框架模式
所有 Python 测试使用一致的 check(name) context manager 模式：

```python
from contextlib import contextmanager
fail = 0

@contextmanager
def check(name):
    global fail
    print(f"[CPYTHON Ln] test: {name}", flush=True)
    try:
        yield
        print(f"[CPYTHON Ln] test: {name} PASS", flush=True)
    except SkipTest as e:
        print(f"[CPYTHON Ln] test: {name} SKIP ({e})", flush=True)
    except Exception as e:
        print(f"[CPYTHON Ln] test: {name} FAIL ({type(e).__name__}: {e})", flush=True)
        fail = 1
```

- 纯 stdlib，无 pytest/unittest
- flush=True 必须（防止 QEMU 串口输出缓冲）
- 退出码 0=全通过，1=有失败

## 开发约定

### 添加兼容性测试
- 命名：`L{num}_{description}.py` 或 `L{num}_{description}.sh`
- 使用 `check()` context manager / `check_file` / `check_exec` 模式
- 在 `compat/runner.py` 的 `LAYER_INFO` 中注册

### 添加基准测试
- 命名：bm_{name}.py（放在 bench/ 下）
- 必须暴露 benchmark() 函数
- 必须有 if __name__ == "__main__": benchmark()
- 纯 stdlib，零外部依赖
- 单次运行 0.1–5 秒

### 依赖管理
- deps/ 只放纯 Python 包
- 需要在 setup.sh 中声明下载逻辑
- 下载失败 → SKIP，不 FAIL
