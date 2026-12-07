"""The 8085 version as an implementation for pc1211's tools and tests
(pc1211's basic/impl.py):

    PC1211_IMPL=pc1211-portal/impl8085.py python3 machine/test_machine.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths                                # noqa: E402
paths.use(paths.BASIC, paths.MACHINE)
from test_basic import Emu as Basic         # noqa: E402,F401
from machine8085 import Machine             # noqa: E402,F401

name = '8085'
