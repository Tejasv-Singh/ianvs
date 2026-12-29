# Copyright 2026 The KubeEdge Authors.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""
Checks the leaderboard of the sandbox example after a run. The example's three test
cases end in three ways: mode=ok finishes, mode=oom exceeds the device's memory limit
and mode=fail raises an error. Exits with 1 and prints what differs if the leaderboard
does not show that.

Usage, from the Ianvs root: python tests/simulation/sandbox_example/check_result.py
./workspace/sandbox_example
"""

import csv
import glob
import os
import sys

EXPECTED_STATUS = {"ok": "SUCCESS", "oom": "OOM_FAILURE", "fail": "EXEC_FAILURE"}
MIN_ACCURACY = 0.9
# system metrics a finished test case must report with a number
NUMERIC_METRICS = ("wall_time_s", "peak_memory_mb", "cpu_utilization_avg")
# the network condition of the example's device_simulation
NETWORK_PROFILE = "50mbps-20ms"


def _number(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def check(workspace):
    """the differences between the example's leaderboard and the expected one."""
    paths = glob.glob(os.path.join(workspace, "**", "rank", "all_rank.csv"), recursive=True)
    if len(paths) != 1:
        return [f"expected one rank/all_rank.csv under {workspace}, found {len(paths)}"]
    with open(paths[0], encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    errors = []
    by_mode = {row.get("basemodel-mode"): row for row in rows}
    for mode, status in EXPECTED_STATUS.items():
        row = by_mode.get(mode)
        if row is None:
            errors.append(f"no test case with mode={mode} on the leaderboard")
        elif row.get("status") != status:
            errors.append(f"mode={mode}: status {row.get('status')}, expected {status}")

    finished = by_mode.get("ok")
    if finished is not None and finished.get("status") == EXPECTED_STATUS["ok"]:
        accuracy = _number(finished.get("accuracy"))
        if accuracy is None or accuracy < MIN_ACCURACY:
            errors.append(f"mode=ok: accuracy {finished.get('accuracy')}, "
                          f"expected at least {MIN_ACCURACY}")
        for metric in NUMERIC_METRICS:
            if _number(finished.get(metric)) is None:
                errors.append(f"mode=ok: {metric} is {finished.get(metric)!r}, "
                              "expected a number")
        if finished.get("network_profile") != NETWORK_PROFILE:
            errors.append(f"mode=ok: network_profile {finished.get('network_profile')}, "
                          f"expected {NETWORK_PROFILE}")
    return errors


def main(argv):
    """checks the workspace given as the only argument."""
    if len(argv) != 2:
        print(__doc__)
        return 2
    errors = check(argv[1])
    for error in errors:
        print(f"FAIL: {error}")
    if not errors:
        print("the sandbox example ended as expected: SUCCESS, OOM_FAILURE and EXEC_FAILURE")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
