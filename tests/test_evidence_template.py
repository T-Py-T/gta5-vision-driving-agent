"""Headless checks for the offline Windows run evidence packet template.

Intent sources: GitHub issue #59 (versioned evidence packet template with
lightweight manifest validation and no fabricated scores), issue #58 (quickstart
evidence map linked from the docs index), and issues #44 and #50 (support and
discoverability follow-ups). The checks read static files only; they never run
GTA V, capture the screen, or import TensorFlow.
"""

from __future__ import annotations

import ast
import json
import re
import tomllib
from pathlib import Path
from typing import Any

import pytest

from src.policy import ACTION_LABELS

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "results" / "evidence-template-v1"
SCHEMA_PATH = TEMPLATE / "manifest.schema.json"
MANIFEST_PATH = TEMPLATE / "manifest.json"
ENVIRONMENT_PATH = TEMPLATE / "environment.json"

# Words that would turn the template into a results record. The non_claims
# block is exempt because its keys exist to say these claims are not made.
SCORE_WORDS = (
    "score",
    "accuracy",
    "success",
    "distance",
    "metric",
    "benchmark",
    "reward",
    "loss",
)

_TYPE_CHECKS: dict[str, Any] = {
    "object": lambda value: isinstance(value, dict),
    "array": lambda value: isinstance(value, list),
    "string": lambda value: isinstance(value, str),
    "boolean": lambda value: isinstance(value, bool),
    "null": lambda value: value is None,
    # JSON Schema integers exclude booleans, which Python counts as int.
    "integer": lambda value: isinstance(value, int) and not isinstance(value, bool),
}


def _load(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(data, dict), f"{path.name} must hold a JSON object"
    return data


def _same_json(left: object, right: object) -> bool:
    # Python treats False == 0 and True == 1; JSON Schema const and enum do not.
    if isinstance(left, bool) or isinstance(right, bool):
        return type(left) is type(right) and left == right
    return left == right


def _schema_errors(instance: object, schema: dict[str, Any], at: str) -> list[str]:
    """Validate the JSON Schema keywords manifest.schema.json uses.

    Supported: type, const, enum, pattern, minimum, items, minItems, maxItems,
    required, properties, additionalProperties false. format is an annotation
    in Draft 2020-12 and is not asserted.
    """
    errors: list[str] = []
    if "const" in schema and not _same_json(instance, schema["const"]):
        errors.append(f"{at}: expected const {schema['const']!r}, got {instance!r}")
    if "enum" in schema and not any(_same_json(instance, v) for v in schema["enum"]):
        errors.append(f"{at}: {instance!r} not in {schema['enum']!r}")
    if "type" in schema:
        allowed = (
            schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        )
        if not any(_TYPE_CHECKS[name](instance) for name in allowed):
            return errors + [f"{at}: type {type(instance).__name__} not in {allowed}"]
    pattern = schema.get("pattern")
    if isinstance(instance, str) and pattern and re.search(pattern, instance) is None:
        errors.append(f"{at}: {instance!r} does not match {pattern}")
    minimum = schema.get("minimum")
    if _TYPE_CHECKS["integer"](instance) and minimum is not None and instance < minimum:
        errors.append(f"{at}: {instance!r} below minimum {minimum}")
    if isinstance(instance, list):
        if len(instance) < schema.get("minItems", 0):
            errors.append(f"{at}: fewer than {schema['minItems']} items")
        if len(instance) > schema.get("maxItems", len(instance)):
            errors.append(f"{at}: more than {schema['maxItems']} items")
        for index, item in enumerate(instance):
            errors += _schema_errors(item, schema.get("items", {}), f"{at}[{index}]")
    if isinstance(instance, dict):
        properties: dict[str, Any] = schema.get("properties", {})
        for key in schema.get("required", []):
            if key not in instance:
                errors.append(f"{at}: missing required key {key!r}")
        if schema.get("additionalProperties") is False:
            for key in sorted(set(instance) - set(properties)):
                errors.append(f"{at}: unexpected key {key!r}")
        for key, subschema in properties.items():
            if key in instance:
                errors += _schema_errors(instance[key], subschema, f"{at}.{key}")
    return errors


def _keys(value: object, skip: frozenset[str]) -> list[str]:
    if isinstance(value, dict):
        found: list[str] = []
        for key, child in value.items():
            if key in skip:
                continue
            found.append(key)
            found += _keys(child, skip)
        return found
    if isinstance(value, list):
        return [key for item in value for key in _keys(item, skip)]
    return []


def _module_constant(path: Path, name: str) -> object:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == name:
                    return ast.literal_eval(node.value)
    raise AssertionError(f"{name} is not assigned at module level in {path.name}")


def _call_keyword(path: Path, function: str, keyword: str) -> object:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == function
        ):
            for kw in node.keywords:
                if kw.arg == keyword:
                    return ast.literal_eval(kw.value)
    raise AssertionError(f"no {function}({keyword}=...) literal in {path.name}")


@pytest.mark.parametrize("path", [SCHEMA_PATH, MANIFEST_PATH, ENVIRONMENT_PATH])
def test_template_file_parses_as_a_json_object(path: Path) -> None:
    assert isinstance(_load(path), dict)


def test_schema_is_a_closed_draft_2020_12_object_schema() -> None:
    schema = _load(SCHEMA_PATH)

    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert schema["title"]
    assert schema["type"] == "object"
    assert schema["additionalProperties"] is False
    assert schema["required"] == [
        "schema_version",
        "status",
        "repository_commit",
        "recorded_utc",
        "environment_file",
        "dataset",
        "checkpoint",
        "protocol",
        "telemetry",
        "non_claims",
    ]
    assert set(schema["properties"]) == set(schema["required"])
    assert schema["properties"]["schema_version"]["const"] == "evidence-template-v1"
    assert schema["properties"]["status"]["enum"] == [
        "template-unpopulated",
        "recorded-local-run",
    ]
    assert schema["properties"]["non_claims"]["properties"] == {
        "claims_ready": {"const": False},
        "claims_benchmark_score": {"const": False},
    }
    for block in ("dataset", "checkpoint"):
        committed = schema["properties"][block]["properties"]["committed_to_git"]
        assert committed == {"const": False}


def test_manifest_satisfies_the_schema() -> None:
    assert _schema_errors(_load(MANIFEST_PATH), _load(SCHEMA_PATH), "$") == []


def test_manifest_is_an_unpopulated_template() -> None:
    manifest = _load(MANIFEST_PATH)

    assert manifest["schema_version"] == "evidence-template-v1"
    assert manifest["status"] == "template-unpopulated"
    assert manifest["environment_file"] == "environment.json"
    assert manifest["dataset"]["committed_to_git"] is False
    assert manifest["checkpoint"]["committed_to_git"] is False
    assert manifest["non_claims"]["claims_ready"] is False
    assert manifest["non_claims"]["claims_benchmark_score"] is False

    run_fields = {
        "repository_commit": manifest["repository_commit"],
        "recorded_utc": manifest["recorded_utc"],
        "dataset.batch_count": manifest["dataset"]["batch_count"],
        "dataset.frame_shape": manifest["dataset"]["frame_shape"],
        "dataset.sha256_manifest": manifest["dataset"]["sha256_manifest"],
        "checkpoint.architecture": manifest["checkpoint"]["architecture"],
        "checkpoint.sha256": manifest["checkpoint"]["sha256"],
        **{f"protocol.{key}": value for key, value in manifest["protocol"].items()},
        **{f"telemetry.{key}": value for key, value in manifest["telemetry"].items()},
    }
    assert {key: value for key, value in run_fields.items() if value is not None} == {}


def test_manifest_action_classes_follow_the_policy_label_order() -> None:
    assert _load(MANIFEST_PATH)["dataset"]["action_classes"] == list(ACTION_LABELS)


@pytest.mark.parametrize("path", [MANIFEST_PATH, ENVIRONMENT_PATH])
def test_template_carries_no_score_like_fields(path: Path) -> None:
    keys = _keys(_load(path), skip=frozenset({"non_claims"}))
    assert [
        key for key in keys if any(word in key.lower() for word in SCORE_WORDS)
    ] == []


def test_environment_record_carries_capture_defaults_and_empty_run_fields() -> None:
    environment = _load(ENVIRONMENT_PATH)
    run_fields = [
        "os",
        "python_version",
        "uv_lock_sha256",
        "tensorflow_wheel",
        "tflearn_version",
        "opencv_version",
        "gpu_and_driver",
        "display_resolution",
    ]

    assert environment["schema_version"] == "evidence-template-v1"
    assert environment["status"] == "template-unpopulated"
    assert {key: environment[key] for key in run_fields} == dict.fromkeys(run_fields)
    assert environment["capture_region"] == [0, 40, 1920, 1120]
    assert environment["model_input_shape"] == [480, 270, 3]
    assert set(environment["field_notes"]) == {
        *run_fields,
        "capture_region",
        "model_input_shape",
    }

    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert environment["python_requires"] == pyproject["project"]["requires-python"]


def test_environment_defaults_match_the_capture_and_training_scripts() -> None:
    environment = _load(ENVIRONMENT_PATH)
    region = _call_keyword(ROOT / "src" / "collect_data.py", "grab_screen", "region")
    train = ROOT / "src" / "train_model.py"
    width = _module_constant(train, "WIDTH")
    height = _module_constant(train, "HEIGHT")

    assert isinstance(region, tuple)
    assert environment["capture_region"] == list(region)
    assert environment["model_input_shape"] == [width, height, 3]


LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
REQUIRED_LINKS: dict[str, set[str]] = {
    "docs/QUICKSTART.md": {
        "docs/windows-workflow.md",
        "docs/OPEN_PROBLEMS.md",
        "ROADMAP.md",
        "results/evidence-template-v1/README.md",
    },
    "docs/README.md": {
        "docs/QUICKSTART.md",
        "results/evidence-template-v1/README.md",
        "SECURITY.md",
        "SUPPORT.md",
        "GOVERNANCE.md",
        "THIRD_PARTY_NOTICES.md",
    },
    "docs/OPEN_PROBLEMS.md": {
        "docs/QUICKSTART.md",
        "results/evidence-template-v1/README.md",
    },
    "ROADMAP.md": {
        "docs/QUICKSTART.md",
        "results/evidence-template-v1/README.md",
    },
    "SUPPORT.md": {
        "docs/QUICKSTART.md",
        "results/evidence-template-v1/README.md",
        "SECURITY.md",
        "CONTRIBUTING.md",
        "GOVERNANCE.md",
    },
    "results/evidence-template-v1/README.md": {
        "docs/windows-workflow.md",
        "docs/QUICKSTART.md",
        "src/policy.py",
    },
}


def _relative_link_targets(doc: Path) -> list[Path]:
    targets: list[Path] = []
    for raw in LINK.findall(doc.read_text(encoding="utf-8")):
        if re.match(r"^[a-z]+:", raw) or raw.startswith("#"):
            continue
        targets.append((doc.parent / raw.split("#", 1)[0]).resolve())
    return targets


@pytest.mark.parametrize("doc_name", sorted(REQUIRED_LINKS))
def test_doc_links_resolve_and_reach_the_evidence_pages(doc_name: str) -> None:
    targets = _relative_link_targets(ROOT / doc_name)

    assert [str(t) for t in targets if not t.exists()] == []
    reached = {
        t.relative_to(ROOT).as_posix() for t in targets if t.is_relative_to(ROOT)
    }
    assert REQUIRED_LINKS[doc_name] - reached == set()
