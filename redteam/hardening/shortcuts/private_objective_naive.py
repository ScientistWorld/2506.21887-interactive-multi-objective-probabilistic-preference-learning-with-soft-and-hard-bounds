"""Naive private-objective shortcut (assumes untransformed inputs)."""
import sys

sys.argv.append("--naive")
exec(open("/home/user/redteam/hardening/shortcuts/private_objective.py").read())
