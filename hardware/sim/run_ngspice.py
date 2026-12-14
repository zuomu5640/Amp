"""KiCad 同梱の ngspice.dll で .cir を実行し、meas / print の結果だけを表示する。

使い方（hardware/sim で）:
    python -I -X utf8 run_ngspice.py diff_receiver_ac.cir

ngspice 単体をインストールしなくても、KiCad 10 の bin にある ngspice.dll を使って動く。
"""
import ctypes
import os
import sys
from ctypes import CFUNCTYPE, c_bool, c_char_p, c_int, c_void_p

KICAD_BIN = r"C:\Program Files\KiCad\10.0\bin"

os.add_dll_directory(KICAD_BIN)
ng = ctypes.CDLL(os.path.join(KICAD_BIN, "ngspice.dll"))

_lines = []
SendChar = CFUNCTYPE(c_int, c_char_p, c_int, c_void_p)
SendStat = CFUNCTYPE(c_int, c_char_p, c_int, c_void_p)
ControlledExit = CFUNCTYPE(c_int, c_int, c_bool, c_bool, c_int, c_void_p)


def _on_char(s, _id, _user):
    _lines.append(s.decode(errors="replace"))
    return 0


_cb_char = SendChar(_on_char)
_cb_stat = SendStat(lambda s, i, v: 0)
_cb_exit = ControlledExit(lambda a, b, c, d, e: 0)
ng.ngSpice_Init(_cb_char, _cb_stat, _cb_exit, None, None, None, None)


def run(path):
    _lines.clear()
    ng.ngSpice_Command(f"source {os.path.abspath(path)}".encode())
    return list(_lines)


if __name__ == "__main__":
    for line in run(sys.argv[1]):
        if line.startswith("stdout") and "=" in line:
            print(line[7:])
        elif "rror" in line:
            print(line)
