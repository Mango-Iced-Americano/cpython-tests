# cpython-tests

[CPython](https://github.com/python/cpython) 分层冒烟测试 + 微基准测试套件，面向嵌入式/自制内核环境，**拉下来就能跑，零硬编码路径依赖**。

## 背景

本套件最初为 [MangoCore](https://github.com/Mango-Iced-Americano/MangoCore)（`#![no_std]` Rust 内核，riscv64 / loongarch64，musl-based CPython）编写，现已拆分为独立仓库。

MangoCore 支持约 218 个 Linux syscall，在 QEMU 上运行完整的 musl-linked CPython。本套件验证 CPython 在自制内核上的兼容性和性能。

## 项目结构

```
.
├── cpython_testcode.sh       # 总入口：顺序运行 compat/ 下所有测试
├── run_cpython.sh            # 环境检测：musl loader、python3、架构、SSL 证书
├── setup.sh                  # 环境诊断 + 可选依赖下载
├── compat/                   # 兼容性测试（L1–L8）
│   ├── runner.py             #   统一运行器
│   ├── L1_binary.sh          #   二进制完整性
│   ├── L2_startup.sh         #   最小启动
│   ├── L3_language.py        #   核心语言特性
│   ├── L4_stdlib.py          #   标准库模块
│   ├── L5_filesystem.py      #   文件系统语义
│   ├── L6_thread.py          #   线程
│   ├── L7_subprocess.py      #   子进程
│   └── L8_network.py         #   网络（DNS/TCP/HTTPS）
├── bench/                    # 微基准测试（纯 stdlib）
│   ├── bench_runner.py       #   基准测试运行器
│   ├── bm_nbody.py           #   N-body 模拟（浮点）
│   └── ...                   #   更多 benchmark
└── deps/                     # 可选纯 Python 依赖（架构无关）
```

## 参考项目

| 部分 | 参考 | 精简策略 |
|------|------|----------|
| **compat/** (兼容性) | [CPython `Lib/test/`](https://github.com/python/cpython/tree/main/Lib/test) — 特别是 [PGO_TESTS](https://github.com/python/cpython/blob/main/Lib/test/libregrtest/pgo.py) | 从 PGO_TESTS 43 项中选取核心模块，用最小化 `check()` context manager 替换 unittest |
| **bench/** (基准) | [python/performance](https://github.com/python/performance)（archived，pyperformance 的前身）— 独立 `bm_*.py` 文件 | 纯 stdlib，零外部依赖，去掉 perf.py 框架，直接 `time.perf_counter()` |

完整版 pyperformance 地址：https://github.com/python/pyperformance（需要 pip 安装，不适合嵌入式环境）。

## 设计原则

1. **拉下来就能跑**：无硬编码绝对路径，自动从脚本所在目录探测 CPython 安装位置
2. **musl loader 自动检测**：自动识别 `ld-musl-riscv64.so.1` / `ld-musl-loongarch64.so.1`
3. **纯 stdlib**：所有 Python 测试零外部包依赖
4. **架构无关**：纯 Python 代码在 rv64 和 la64 上通用；如果需要外部依赖，只取纯 Python 包（`.py` 文件，无 `.so`）
5. **外部包可选**：如果下载失败，相关测试 SKIP 而非 FAIL

## 快速开始

```bash
# 1. 查看环境
./setup.sh

# 2. 运行所有兼容性测试
./cpython_testcode.sh
python3 compat/runner.py            # 同上（Python 运行器）
python3 compat/runner.py L3 L4 L5  # 运行指定层级

# 3. 运行所有基准测试
python3 bench/bench_runner.py

# 4. 运行单个基准测试
python3 bench/bench_runner.py bm_nbody

# 5. 通过 musl loader 运行（在 MangoCore 环境内）
. ./run_cpython.sh
./run_cpython.sh --exec compat/L3_language.py
```

## 环境变量

| 变量 | 默认 | 说明 |
|------|------|------|
| `CPYTHON_ROOT` | 自动检测 | CPython 安装根目录（含 `usr/bin/python3`） |
| `CPYTHON_LD` | 自动检测 | musl 动态链接器路径 |
| `CPYTHON_PY` | 自动检测 | python3 二进制路径 |
| `CPYTHON_L8_REQUIRE_NET` | 未设置 | `1` 时 L8 网络测试从 SKIP 变 FAIL |
| `CPYTHON_TEST_TMPDIR` | 自动选择 | L5 文件系统测试临时目录候选 |

## 测试层级含义

| 层级 | 含义 |
|------|------|
| L1 | 二进制完整性 — 文件都在这儿吗？ |
| L2 | 最小启动 — 能 `--version` 吗？退出码对吗？ |
| L3 | 核心语言 — 算术、字符串、列表、字典、异常、闭包能跑吗？ |
| L4 | 标准库 — os/time/math/json/re/hashlib/zlib/sqlite3 能用吗？ |
| L5 | 文件系统 — open/read/write/rename/symlink/ftruncate/fsync 行为对吗？ |
| L6 | 线程 — start/join/lock/Queue 对吗？ |
| L7 | 子进程 — fork/exec/capture_output/PIPE 对吗？ |
| L8 | 网络 — socket/socketpair/DNS/TCP/HTTPS 对吗？（网络不可用时 SKIP） |

层级编号参考 OS 竞赛测试惯例：数字越大越复杂。

## 添加新测试

### 兼容性测试
1. 在 `compat/` 下创建 `L{num}_{name}.py` 或 `.sh`
2. 使用 `check()` context manager 模式（Python）或 `check_file`/`check_exec` 模式（shell）
3. 在 `compat/runner.py` 的 `LAYER_INFO` 中注册

### 基准测试
1. 在 `bench/` 下创建 `bm_{name}.py`
2. 必须暴露 `benchmark()` 函数
3. 必须有 `if __name__ == "__main__": benchmark()`
4. 纯 stdlib，零外部依赖

## License

GPL-3.0（与上游 MangoCore 保持一致）
