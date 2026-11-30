#!/usr/bin/env python3
"""Sys Dashboard launcher."""

import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from sys_dashboard.app import main

if __name__ == "__main__":
    sys.exit(main())
