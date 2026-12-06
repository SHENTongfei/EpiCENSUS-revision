# -*- coding: utf-8 -*-
lines = open(r"C:\Users\TS\.agents\skills\embedding\scripts\eb_guard.log", encoding="utf-8").read().splitlines()
print("\n".join(lines[-30:]))