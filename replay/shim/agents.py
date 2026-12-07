"""Replay stub (see signed.py)."""
from signed import Agent
def lab_host(): return None
class Role:
    def __init__(self, role, log, host): self.a, self.log = Agent(role), log
    def put(self, rec): return rec
