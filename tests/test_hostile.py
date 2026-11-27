"""Hostile-input and extra-mutant tests, run against the real policy/ directory.

Each case writes one input file and runs `conftest test`. Verdict classes:
PASS (exit 0, no failures), a deny code (exit 1 and that code present), ERROR
(exit 1, an Error on stderr, no JSON verdict).
Known open gaps are marked xfail(strict=True) so they flip to a failure when fixed.
"""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
CONFTEST = shutil.which("conftest") or "/opt/homebrew/bin/conftest"

GB = {"kind": "storage_bucket", "name": "b", "public_access": False,
      "encryption": {"enabled": True},
      "tags": {"owner": "team-a", "data_classification": "internal"}}
GE = {"kind": "model_endpoint", "name": "e", "model": "acme-small-1", "public": False,
      "tags": {"owner": "team-a", "data_classification": "internal"}}


def mk(base, **over):
    out = json.loads(json.dumps(base))
    out.update(over)
    return json.dumps(out).encode()


def with_tags(base, **tags):
    out = json.loads(json.dumps(base))
    out["tags"] = tags
    return json.dumps(out).encode()


def without(base, key):
    return json.dumps({k: v for k, v in base.items() if k != key}).encode()


def verdict(policy_dir, path):
    r = subprocess.run([CONFTEST, "test", "-p", str(policy_dir), str(path), "--output", "json"],
                       capture_output=True, text=True, cwd=ROOT, timeout=120)
    try:
        data = json.loads(r.stdout)
    except ValueError:
        data = None
    if data is None:
        return ("ERROR" if r.returncode != 0 and "Error" in r.stderr else "UNPARSED"), set()
    codes = {f["msg"].split(":")[0] for d in data for f in (d.get("failures") or [])}
    if r.returncode == 0 and not codes:
        return "PASS", codes
    return ("DENY" if r.returncode != 0 and codes else "UNPARSED"), codes


def check(policy_dir, tmp_path, name, body, expect):
    p = tmp_path / name
    p.write_bytes(body)
    kind, codes = verdict(policy_dir, p)
    if expect in ("PASS", "ERROR"):
        return kind == expect
    return kind == "DENY" and expect in codes


DENY_CASES = [
    ("owner_number.json", with_tags(GB, owner=123, data_classification="internal"), "TAG_OWNER_MISSING"),
    ("owner_list.json", with_tags(GB, owner=["a"], data_classification="internal"), "TAG_OWNER_MISSING"),
    ("owner_null.json", with_tags(GB, owner=None, data_classification="internal"), "TAG_OWNER_MISSING"),
    ("owner_punct.json", with_tags(GB, owner="!!!---", data_classification="internal"), "TAG_OWNER_MISSING"),
    ("owner_nbsp.json", with_tags(GB, owner="\u00a0", data_classification="internal"), "TAG_OWNER_MISSING"),
    ("owner_bidi.json", with_tags(GB, owner="\u202e\u2066\ufeff", data_classification="internal"), "TAG_OWNER_MISSING"),
    ("owner_combining.json", with_tags(GB, owner="\u0301", data_classification="internal"), "TAG_OWNER_MISSING"),
    ("owner_emoji.json", with_tags(GB, owner="\U0001F600", data_classification="internal"), "TAG_OWNER_MISSING"),
    ("class_case.json", with_tags(GB, owner="a", data_classification="Internal"), "TAG_CLASSIFICATION_INVALID"),
    ("class_trailing.json", with_tags(GB, owner="a", data_classification="internal "), "TAG_CLASSIFICATION_INVALID"),
    ("class_list.json", with_tags(GB, owner="a", data_classification=["internal"]), "TAG_CLASSIFICATION_INVALID"),
    ("tags_string.json", mk(GB, tags="x"), "TAG_OWNER_MISSING"),
    ("tags_null.json", mk(GB, tags=None), "TAG_CLASSIFICATION_INVALID"),
    ("public_string.json", mk(GB, public_access="false"), "BUCKET_PUBLIC"),
    ("public_zero.json", mk(GB, public_access=0), "BUCKET_PUBLIC"),
    ("public_null.json", mk(GB, public_access=None), "BUCKET_PUBLIC"),
    ("enc_string.json", mk(GB, encryption={"enabled": "true"}), "BUCKET_UNENCRYPTED"),
    ("enc_one.json", mk(GB, encryption={"enabled": 1}), "BUCKET_UNENCRYPTED"),
    ("ep_public_missing.json", without(GE, "public"), "ENDPOINT_PUBLIC"),
    ("ep_public_string.json", mk(GE, public="false"), "ENDPOINT_PUBLIC"),
    ("model_missing.json", without(GE, "model"), "MODEL_NOT_ALLOWED"),
    ("model_null.json", mk(GE, model=None), "MODEL_NOT_ALLOWED"),
    ("model_list.json", mk(GE, model=["acme-small-1"]), "MODEL_NOT_ALLOWED"),
    ("model_upper.json", mk(GE, model="ACME-SMALL-1"), "MODEL_NOT_ALLOWED"),
    ("model_trailing.json", mk(GE, model="acme-small-1 "), "MODEL_NOT_ALLOWED"),
    ("model_prefix.json", mk(GE, model="acme-evil-9"), "MODEL_NOT_ALLOWED"),
    ("kind_list.json", mk(GB, kind=["storage_bucket"]), "KIND_UNKNOWN"),
    ("kind_upper.json", mk(GB, kind="Storage_Bucket"), "KIND_UNKNOWN"),
    ("kind_nbsp.json", mk(GB, kind="storage_bucket\u00a0"), "KIND_UNKNOWN"),
    ("kind_null.json", mk(GB, kind=None), "KIND_UNKNOWN"),
    ("kind_new.json", mk(GB, kind="k8s_pod"), "KIND_UNKNOWN"),
    ("name_object_public.json", mk(GB, name={"a": 1}, public_access=True), "BUCKET_PUBLIC"),
    ("array_bad.json", b"[" + mk(GB, public_access=True) + b"]", "BUCKET_PUBLIC"),
    ("array_mixed.json", b"[" + mk(GB) + b"," + mk(GB, public_access=True) + b"]", "BUCKET_PUBLIC"),
    ("array_nested_bad.json", b"[[" + mk(GB, public_access=True) + b"]]", "KIND_UNKNOWN"),
    ("array_empty_obj.json", b"[{}]", "KIND_UNKNOWN"),
    ("json_null.json", b"null", "KIND_UNKNOWN"),
    ("dup_false_then_true.json",
     b'{"kind":"storage_bucket","public_access":false,"public_access":true,'
     b'"encryption":{"enabled":true},"tags":{"owner":"a","data_classification":"internal"}}',
     "BUCKET_PUBLIC"),
    ("yaml_empty.yaml", b"", "KIND_UNKNOWN"),
    ("yaml_comment_only.yaml", b"# nothing\n", "KIND_UNKNOWN"),
    ("yaml_scalar.yaml", b"storage_bucket\n", "KIND_UNKNOWN"),
    ("yaml_dashes.yaml", b"---\n", "KIND_UNKNOWN"),
    ("yaml_multidoc_bad_second.yaml",
     b"kind: storage_bucket\nname: a\npublic_access: false\nencryption: {enabled: true}\n"
     b"tags: {owner: a, data_classification: internal}\n---\nkind: storage_bucket\nname: b\n"
     b"public_access: true\nencryption: {enabled: true}\n"
     b"tags: {owner: a, data_classification: internal}\n",
     "BUCKET_PUBLIC"),
]

PASS_CASES = [
    ("good_bucket.json", mk(GB)),
    ("good_endpoint.json", mk(GE)),
    ("model_medium.json", mk(GE, model="acme-medium-2")),
    ("class_restricted.json", with_tags(GB, owner="a", data_classification="restricted")),
    ("class_public.json", with_tags(GB, owner="a", data_classification="public")),
    ("owner_single_letter.json", with_tags(GB, owner="a", data_classification="internal")),
    ("yml_extension.yml",
     b"kind: storage_bucket\nname: a\npublic_access: false\nencryption: {enabled: true}\n"
     b"tags: {owner: a, data_classification: internal}\n"),
]

ERROR_CASES = [
    ("empty.json", b""),
    ("blank.json", b"  \n "),
    ("trailing_comma.json", b'{"kind":"storage_bucket",}'),
    ("comment.json", b'{"kind":"storage_bucket"} // x'),
    ("nul.json", b'{"kind":"storage_bucket","name":"a\x00b","public_access":true}'),
    ("huge_number.json", b'{"kind":"storage_bucket","public_access":1e999}'),
    ("deep.json", b'{"kind":"storage_bucket","x":' + b"[" * 20000 + b"]" * 20000 + b"}"),
    ("tab.yaml", b"kind: storage_bucket\n\tname: a\n"),
]


@pytest.mark.parametrize("name,body,code", DENY_CASES, ids=[c[0] for c in DENY_CASES])
def test_hostile_denied_with_code(tmp_path, name, body, code):
    assert check(ROOT / "policy", tmp_path, name, body, code)


@pytest.mark.parametrize("name,body", PASS_CASES, ids=[c[0] for c in PASS_CASES])
def test_valid_variant_passes(tmp_path, name, body):
    assert check(ROOT / "policy", tmp_path, name, body, "PASS")


@pytest.mark.parametrize("name,body", ERROR_CASES, ids=[c[0] for c in ERROR_CASES])
def test_unparseable_errors_loudly(tmp_path, name, body):
    assert check(ROOT / "policy", tmp_path, name, body, "ERROR")


@pytest.mark.xfail(strict=True, reason="OPEN: an empty top-level array yields zero documents, so conftest exits 0 with no verdict")
@pytest.mark.parametrize("name,body", [("empty_array.json", b"[]"), ("empty_array.yaml", b"[]\n")])
def test_empty_array_is_not_a_pass(tmp_path, name, body):
    assert check(ROOT / "policy", tmp_path, name, body, "KIND_UNKNOWN")


# (name, policy file, old text, new text, discriminating input name, body, expected on the real policy)
EXTRA_MUTANTS = [
    ("prefix match instead of allowlist", "model_endpoint.rego", "input.model in allowed_models",
     'startswith(input.model, "acme-")', mk(GE, model="acme-evil-9"), "MODEL_NOT_ALLOWED"),
    ("widen classifications", "tags.rego", '"restricted"}', '"restricted", "secret"}',
     with_tags(GB, owner="a", data_classification="secret"), "TAG_CLASSIFICATION_INVALID"),
    ("drop restricted classification", "tags.rego", '"confidential", "restricted"}', '"confidential"}',
     with_tags(GB, owner="a", data_classification="restricted"), "PASS"),
    ("drop public classification", "tags.rego", '{"public", "internal"', '{"internal"',
     with_tags(GB, owner="a", data_classification="public"), "PASS"),
    ("drop acme-medium-2", "model_endpoint.rego", '"acme-small-1", "acme-medium-2"', '"acme-small-1"',
     mk(GE, model="acme-medium-2"), "PASS"),
    ("widen kinds", "tags.rego", '"model_endpoint"}', '"model_endpoint", "k8s_pod"}',
     mk(GB, kind="k8s_pod"), "KIND_UNKNOWN"),
    ("owner regex accepts punctuation", "tags.rego", "[\\p{L}\\p{N}]", "[\\p{L}\\p{N}\\p{P}]",
     with_tags(GB, owner="!!!---", data_classification="internal"), "TAG_OWNER_MISSING"),
    ("owner regex accepts symbols", "tags.rego", "[\\p{L}\\p{N}]", "[\\p{L}\\p{N}\\p{S}]",
     with_tags(GB, owner="$+", data_classification="internal"), "TAG_OWNER_MISSING"),
    ("owner regex accepts combining marks", "tags.rego", "[\\p{L}\\p{N}]", "[\\p{L}\\p{N}\\p{M}]",
     with_tags(GB, owner="\u0301", data_classification="internal"), "TAG_OWNER_MISSING"),
]


@pytest.mark.parametrize("name,fname,old,new,body,expect", EXTRA_MUTANTS, ids=[m[0] for m in EXTRA_MUTANTS])
def test_extra_mutant_is_distinguished(tmp_path, name, fname, old, new, body, expect):
    # real policy gives the expected verdict (clean control) ...
    assert check(ROOT / "policy", tmp_path, "real.json", body, expect)
    # ... and the mutated copy does not (the planted change is visible)
    mdir = tmp_path / "mutant"
    shutil.copytree(ROOT / "policy", mdir)
    text = (mdir / fname).read_text()
    assert text.count(old) == 1
    (mdir / fname).write_text(text.replace(old, new))
    assert not check(mdir, tmp_path, "mut.json", body, expect)
