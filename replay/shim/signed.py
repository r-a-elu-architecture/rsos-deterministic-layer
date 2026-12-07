"""Replay stub: the published runs sign every record into an SRC-X.5 log through the lab's core, which is not part of this release.
The answers do not depend on signing; this stub keeps the same calls and signs nothing (head = None)."""
DERIVE = None
class _X:
    @staticmethod
    def main(args): return 0
    @staticmethod
    def check(rec): return []
X = _X()
class SignedLog:
    def __init__(self, d): self.d, self.recs = d, {}
    def head(self): return None
class Agent:
    def __init__(self, role): self.id = role
