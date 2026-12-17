"""Fail closed on a missing original release or a changed Block F package."""

import re
from subprocess import check_output

ORIGINAL = "block-f-v1.0-final"
PIN = "3b440a3791381022f607a87f272399a36d112e5e"


def check(tag, candidate, published, target, ancestor, unchanged):
    if not re.fullmatch(r"block-f-v[0-9]+\.[0-9]+(?:\.[0-9]+)?-final", tag):
        raise ValueError("Unexpected tag")
    if tag == ORIGINAL and published != PIN:
        raise ValueError("Original release missing or moved")
    if not published:
        if target:
            raise ValueError("Release without tag")
        return "create"
    if not target:
        if tag == ORIGINAL or candidate != published:
            raise ValueError("Orphaned tag")
        return "create"
    if published != target or not ancestor or not unchanged:
        raise ValueError("Release target, ancestry or package mismatch")
    return "verify"


def git(*args):
    return check_output(["git", *args], text=True).strip()


if __name__ == "__main__":
    import sys

    tag, candidate, target = sys.argv[1:]
    ref = "refs/tags/" + tag
    published = (
        git("rev-parse", "--verify", ref + "^{commit}")
        if git("tag", "--list", tag)
        else ""
    )
    if published:
        git("merge-base", "--is-ancestor", published, candidate)
        git("diff", "--exit-code", published, candidate, "--", "block-f/")
    print(check(tag, candidate, published, target, True, True))
