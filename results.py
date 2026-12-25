"""Reads test results in the JUnit XML format, which pytest and most other tools can write."""

import hashlib
import xml.etree.ElementTree as ET
from dataclasses import dataclass


@dataclass(frozen=True)
class Result:
    name: str
    passed: bool
    message: str = ""

    @property
    def tag(self) -> str:
        """A short tag that is always the same for the same test. It is how we find its ticket."""
        return "autotest-" + hashlib.sha256(self.name.encode()).hexdigest()[:12]


def read_results(path: str) -> list[Result]:
    results = []
    for case in ET.parse(path).getroot().iter("testcase"):
        if case.find("skipped") is not None:
            continue
        name = f"{case.get('classname', '')}.{case.get('name', '')}".strip(".")
        problem = case.find("failure")
        if problem is None:
            problem = case.find("error")
        if problem is None:
            results.append(Result(name, True))
        else:
            text = problem.get("message") or problem.text or "no message"
            results.append(Result(name, False, text.strip()))
    return results
