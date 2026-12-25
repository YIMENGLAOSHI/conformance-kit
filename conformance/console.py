"""stdout / stderr 的编码兜底。

本工具的输出以中文为主。Windows 上 ``sys.stdout`` 的默认编码是控制台代码页
（cp936 / cp1252），一旦输出到管道或重定向文件就会 ``UnicodeEncodeError`` 直接崩——
实例：CI 的 ``windows-latest`` 上 ``tools/build_tables.py --check`` 在最后一行
``print("...一致（%d 个文件）")`` 处抛出 ``charmap_encode`` 错误，命令以 1 退出，
把"表体一致"误判成"表体漂移"。

处置：交互终端保留本机编码但把错误降级为替换字符（不缺字就不崩，仍是本地可读编码）；
管道与重定向则统一 UTF-8，让 CI 日志与 ``subprocess(..., encoding="utf-8")`` 的结果稳定。
"""

from __future__ import annotations

import sys
from typing import Any


def _harden(stream: Any) -> None:
    if stream is None or not hasattr(stream, "reconfigure"):
        return
    try:
        if stream.isatty():
            stream.reconfigure(errors="replace")
        else:
            stream.reconfigure(encoding="utf-8", errors="replace")
    except (ValueError, OSError):
        pass


def harden_streams() -> None:
    """幂等：重复调用无副作用。"""
    _harden(sys.stdout)
    _harden(sys.stderr)
