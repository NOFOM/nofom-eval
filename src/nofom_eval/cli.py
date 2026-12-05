# SPDX-FileCopyrightText: 2026 Flapmax (FLAPMX LLC)
# SPDX-License-Identifier: BSD-3-Clause
"""NOFOM Eval operator CLI."""

import argparse
import json
import os
import sys
from pathlib import Path

from nofom_eval.config import ConfigError, Settings
from nofom_eval.contract import SealedRunMessage
from nofom_eval.inputs import load_index, resolve_input_dir
from nofom_eval.report import aggregate, load_classes, load_reference, read_bounded, write_report
from nofom_eval.runner import SealedRunner
from nofom_eval.sandbox import filesystem_type

VERSION = "nofom-eval-0.1.0"
DEFAULTS = {
    "OCI_ENV": "review",
    "AWS_REGION": "us-east-1",
    "OCI_EVAL_QUEUE_URL": "https://example.invalid/unused",
    "OCI_EVAL_DLQ_URL": "https://example.invalid/unused",
    "OCI_OUTBOX_BASE_URL": "https://example.invalid",
    "OCI_EVAL_OUTBOX_CREDENTIAL_SECRET": "unused-local-cli",
    "OCI_EVAL_MAX_RUN_SECONDS": "1800",
    "OCI_EVAL_VISIBILITY_TIMEOUT_SECONDS": "2520",
    "OCI_SANDBOX_NETWORK_MODE": "none",
    "OCI_SANDBOX_MEMORY_MIB": "4096",
    "OCI_SANDBOX_CPUS": "2",
    "OCI_SANDBOX_PIDS_LIMIT": "512",
    "OCI_SANDBOX_OUTPUT_TMPFS_MIB": "64",
    "OCI_SANDBOX_READONLY_ROOTFS": "true",
    "OCI_SANDBOX_DROP_ALL_CAPABILITIES": "true",
    "OCI_SANDBOX_NO_NEW_PRIVILEGES": "true",
    "OCI_SANDBOX_RUN_AS_NON_ROOT": "true",
    "OCI_SANDBOX_REQUIRE_DIGEST": "true",
    "OCI_SANDBOX_PRUNE_IMAGE_AFTER_RUN": "true",
    "OCI_SANDBOX_REQUIRE_TMPFS_OUTPUT": "true",
    "OCI_SANDBOX_NON_ROOT_UID": "65534",
    "OCI_SANDBOX_NON_ROOT_GID": "65534",
    "OCI_SANDBOX_POLL_INTERVAL_SEC": "1",
    "OCI_METRICS_NAMESPACE": "NOFOM/Review",
    "OCI_RUN_DURATION_METRIC": "RunDurationSeconds",
}


def validate_policy(settings, message=None):
    s = settings.sandbox
    if s.weakened_controls() or not settings.require_tmpfs_output:
        raise ValueError("NOFOM refuses weakened isolation controls")
    if message is not None and message.routeVersion != VERSION:
        raise ValueError(f"routeVersion must be {VERSION}")
    if (s.memory_mib, s.cpus, s.pids_limit, s.output_cap_mib, settings.max_run_seconds) != (
        4096,
        2.0,
        512,
        64,
        1800,
    ):
        raise ValueError("Envelope differs from declared NOFOM policy")
    if (s.non_root_uid, s.non_root_gid, s.poll_interval_sec) != (65534, 65534, 1.0):
        raise ValueError("Execution identity or polling interval differs from declaration")


def validate_output_root(path):
    if path.is_symlink() or not path.is_dir() or filesystem_type(path) != "tmpfs":
        raise ValueError("output root must be an existing dedicated tmpfs directory")
    capacity = os.statvfs(path).f_blocks * os.statvfs(path).f_frsize
    if capacity > 64 * 1024 * 1024 or capacity <= 0:
        raise ValueError("output filesystem must have a kernel capacity <=64 MiB")
    if path.stat().st_uid != os.geteuid() or path.stat().st_mode & 0o077:
        raise ValueError("output root must belong to this operator with mode 0700")


class LocalMetrics:
    def run_duration(self, seconds):
        pass


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog="Use nofom-eval score --help for portable scoring of prediction files.",
    )
    parser.add_argument("--version", action="version", version=VERSION)
    parser.add_argument("dispatch", nargs="?", type=Path)
    parser.add_argument("--preflight", action="store_true")
    parser.add_argument("--input-root", type=Path)
    parser.add_argument("--output-root", type=Path)
    parser.add_argument("--labels", type=Path, help="operator-only reference labels")
    parser.add_argument(
        "--result", type=Path, help="new operator-only JSON file (never overwritten)"
    )
    return parser.parse_args(argv)


def score(argv):
    parser = argparse.ArgumentParser(prog="nofom-eval score")
    parser.add_argument("--task", type=Path, required=True)
    parser.add_argument("--labels", type=Path, required=True)
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--result", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        index = load_index(args.task)
        labels = load_reference(args.labels, index)
        write_report(args.result, aggregate(labels, load_classes(args.predictions, index)))
    except Exception as err:
        print(json.dumps({"status": "FAILED", "errorType": type(err).__name__}), file=sys.stderr)
        return 2
    return 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == "score":
        return score(argv[1:])
    args = parse_args(argv)
    client = None
    lock_fd = None
    try:
        import fcntl

        env = {**DEFAULTS, **os.environ}
        if args.input_root:
            env["OCI_EVAL_INPUT_ROOT"] = str(args.input_root.resolve())
        if args.output_root:
            env["OCI_EVAL_OUTPUT_ROOT"] = str(args.output_root.absolute())
        settings = Settings.from_env(env)
        validate_policy(settings)
        import docker

        client = docker.from_env(timeout=30)
        if not client.api.base_url.startswith("http+docker://"):
            raise ValueError("Use a local Unix-socket Docker daemon, not a remote Docker host")
        client.ping()
        info = client.info()
        if info.get("OSType") != "linux" or any(
            info.get(k) is not True
            for k in ("MemoryLimit", "SwapLimit", "CpuCfsQuota", "PidsLimit")
        ):
            raise ValueError("Linux Docker must support memory, swap, CPU quota and PID limits")
        validate_output_root(settings.output_root)
        if args.preflight:
            print(
                json.dumps(
                    {
                        "status": "READY_FOR_DOCKER_TESTS",
                        "routeVersion": VERSION,
                        "note": "Preflight is not an isolation or conformance test",
                    }
                )
            )
            return 0
        if args.dispatch is None or args.result is None or args.labels is None:
            raise ValueError("dispatch, --labels and --result are required for execution")
        message = SealedRunMessage.model_validate_json(read_bounded(args.dispatch, 1024 * 1024))
        validate_policy(settings, message)
        task = resolve_input_dir(settings.input_root, message.taskSlug)
        index = load_index(task)
        label_path = args.labels.resolve()
        if label_path.is_relative_to(task) or label_path.is_relative_to(
            settings.output_root.resolve()
        ):
            raise ValueError("Reference labels must be outside the container mounts")
        if args.result.exists() or args.result.is_symlink():
            raise FileExistsError(args.result)
        labels = load_reference(label_path, index)
        # Lock serializes all NOFOM runs using this output filesystem.
        lock_fd = os.open(
            settings.output_root / ".nofom.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600
        )
        fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        result = SealedRunner(settings, client, LocalMetrics(), collect_model_logs=False).run(
            message
        )
        if result.failure:
            report = {
                "schemaVersion": 1,
                "status": "FAILED",
                "failure": {"code": result.failure.code.value},
            }
        else:
            report = aggregate(labels, result.predictions or {})
        write_report(args.result, report)
        print(
            json.dumps(
                {"status": "FAILED" if result.failure else "COMPLETED", "routeVersion": VERSION}
            )
        )
        return 1 if result.failure else 0
    except Exception as err:
        # No credentials, model output or raw exception data on public stdout.
        print(
            json.dumps({"status": "NOT_READY_OR_FAILED", "errorType": type(err).__name__}),
            file=sys.stderr,
        )
        if isinstance(err, (ValueError, ConfigError)):
            print("Check dispatch, policy and host setup in README.md.", file=sys.stderr)
        return 2
    finally:
        if lock_fd is not None:
            os.close(lock_fd)
        if client is not None:
            client.close()


if __name__ == "__main__":
    raise SystemExit(main())
