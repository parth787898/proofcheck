import hashlib
import json

from proofcheck import load_claims, main, sha256_of, verify_claim, verify_claims


def make_file(tmp_path, name="data.txt", content="hello proofcheck\n"):
    path = tmp_path / name
    path.write_text(content, encoding="utf-8")
    return path


def test_exists_pass_and_fail(tmp_path):
    make_file(tmp_path)
    assert verify_claim({"path": "data.txt", "type": "exists"}, tmp_path)["status"] == "pass"
    assert verify_claim({"path": "missing.txt", "type": "exists"}, tmp_path)["status"] == "fail"


def test_sha256_pass_and_fail(tmp_path):
    path = make_file(tmp_path)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    claim = {"path": "data.txt", "type": "sha256", "expected": digest.upper()}
    assert verify_claim(claim, tmp_path)["status"] == "pass"
    claim["expected"] = "0" * 64
    assert verify_claim(claim, tmp_path)["status"] == "fail"
    assert sha256_of(path) == digest


def test_size_and_contains(tmp_path):
    path = make_file(tmp_path)
    size = {"path": "data.txt", "type": "size", "expected": path.stat().st_size}
    assert verify_claim(size, tmp_path)["status"] == "pass"
    size["expected"] += 1
    assert verify_claim(size, tmp_path)["status"] == "fail"
    found = {"path": "data.txt", "type": "contains", "expected": "proofcheck"}
    assert verify_claim(found, tmp_path)["status"] == "pass"
    found["expected"] = "not in the file"
    assert verify_claim(found, tmp_path)["status"] == "fail"


def test_uncheckable_claims_never_pass(tmp_path):
    make_file(tmp_path)
    unknown = {"path": "data.txt", "type": "telepathy", "expected": True}
    assert verify_claim(unknown, tmp_path)["status"] == "error"
    missing_hash = {"path": "missing.txt", "type": "sha256", "expected": "0" * 64}
    assert verify_claim(missing_hash, tmp_path)["status"] == "fail"
    bad_expected = {"path": "data.txt", "type": "size", "expected": "big"}
    assert verify_claim(bad_expected, tmp_path)["status"] == "error"
    assert verify_claim("not a claim", tmp_path)["status"] == "error"


def test_verify_claims_and_load_claims(tmp_path):
    make_file(tmp_path)
    claims_file = tmp_path / "claims.json"
    claims_file.write_text(
        json.dumps({"claims": [{"path": "data.txt", "type": "exists"}]}),
        encoding="utf-8",
    )
    claims = load_claims(claims_file)
    results = verify_claims(claims, base_dir=tmp_path)
    assert [result["status"] for result in results] == ["pass"]


def test_cli_exit_codes(tmp_path, capsys):
    make_file(tmp_path)
    good = tmp_path / "good.json"
    good.write_text(json.dumps([{"path": "data.txt", "type": "exists"}]), encoding="utf-8")
    assert main([str(good), "--base", str(tmp_path)]) == 0
    assert "1/1 claims passed" in capsys.readouterr().out
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps([{"path": "missing.txt", "type": "exists"}]), encoding="utf-8")
    assert main([str(bad), "--base", str(tmp_path)]) == 1
    assert main([str(tmp_path / "nope.json")]) == 2


def test_cli_json_and_hash(tmp_path, capsys):
    path = make_file(tmp_path)
    claims = tmp_path / "claims.json"
    claims.write_text(json.dumps([{"path": "data.txt", "type": "exists"}]), encoding="utf-8")
    assert main(["--json", str(claims), "--base", str(tmp_path)]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["passed"] == 1
    assert payload["results"][0]["status"] == "pass"
    assert main(["--hash", str(path)]) == 0
    assert capsys.readouterr().out.strip() == sha256_of(path)
