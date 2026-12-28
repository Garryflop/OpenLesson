"""Automated tests of the AI summary proof of concept. They need no LLM: the server is mocked."""
import json

import httpx

import poc_lib

VALID_EN = {
    "summary": "Colleagues rated the lesson highly. The live pytest demo and the real bug examples were praised.",
    "sentiment": "positive",
    "strengths": ["Clear live demo of boundary tests in pytest", "Real bug examples from a banking app"],
    "improvements": ["The demo pace was too fast for some students"],
    "recommendations": ["Add a pair-testing activity", "Keep time for the exit ticket"],
}


def answer(content: str, usage=None) -> httpx.Response:
    return httpx.Response(200, json={"choices": [{"message": {"content": content}, "finish_reason": "stop"}],
                                     "usage": usage or {"prompt_tokens": 600, "completion_tokens": 200}})


def test_valid_answer_is_stored_as_an_llm_summary(db, sets, mock_llm):
    """TC-26: a schema-valid answer is accepted, and the run record shows the model and the token counts."""
    mock_llm(lambda request: answer(json.dumps(VALID_EN)))
    lesson = poc_lib.seed_lesson(db, sets["EN"])
    r = poc_lib.run_once(db, lesson, sets["EN"], "local", "qwen2.5:7b", 1)
    assert r["valid_json"] and r["provider_used"] == "local_llm" and r["model_used"] == "qwen2.5:7b"
    assert r["error"] is None and r["result"]["strengths"] == VALID_EN["strengths"]
    assert (r["prompt_tokens"], r["completion_tokens"]) == (600, 200)
    assert r["checks"]["language_ok"] and r["checks"]["counts_ok"] and r["checks"]["names_absent"]


def test_invalid_answer_falls_back_and_fails_the_experiment(db, sets, mock_llm):
    """TC-27: an answer that breaks the schema is rejected, the rule-based summary is stored, the verdict is fail."""
    mock_llm(lambda request: answer('{"summary": "ok", "unexpected": true}'))
    lesson = poc_lib.seed_lesson(db, sets["RU"])
    r = poc_lib.run_once(db, lesson, sets["RU"], "local", "qwen2.5:7b", 1)
    assert not r["valid_json"] and r["provider_used"] == "local" and r["error"]
    assert r["result"]["summary"]  # the staff still get the rule-based summary
    assert poc_lib.verdict([r], [])["status"] == "fail"


def test_prompt_goes_to_the_local_server_with_reviews_but_without_reviewer_names(db, sets, mock_llm):
    """TC-28 (NFR-4): with the local provider the reviews go only to the local endpoint, without author names."""
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return answer(json.dumps(VALID_EN))

    mock_llm(handler)
    kk = sets["KK"]
    lesson = poc_lib.seed_lesson(db, kk)
    poc_lib.run_once(db, lesson, kk, "local", "qwen2.5:7b", 1)
    assert len(seen) == 1 and seen[0].url.host == "localhost" and seen[0].url.port == 11434
    body = json.loads(seen[0].content)
    prompt = "\n".join(m["content"] for m in body["messages"])
    assert body["model"] == "qwen2.5:7b"
    for review in kk["reviews"]:
        assert review["strengths"] in prompt and review["improvements"] in prompt
        assert review["author"] not in prompt
    assert "қазақ тілінде" in prompt.lower()  # the answer language is the requested one (Kazakh)


def test_verdict_follows_the_sketch_4_rule():
    """TC-29: pass only with all outputs valid and zero invented points from both team raters."""
    ok = [{"output_id": f"X-r{i}", "valid_json": True} for i in range(18)]
    clean = [{"output_id": "X-r0", "rater_dana": "0", "rater_amina": "0", "precheck_claude": "0"}]
    assert poc_lib.verdict(ok, clean)["status"] == "pass"
    invented = [{"output_id": "X-r0", "rater_dana": "0", "rater_amina": "1", "precheck_claude": "0"}]
    assert poc_lib.verdict(ok, invented)["status"] == "fail"
    broken = ok[:-1] + [{"output_id": "X-r17", "valid_json": False}]
    assert poc_lib.verdict(broken, clean)["status"] == "fail"
    half = ok[:9]
    unrated = [{"output_id": "X-r0", "rater_dana": "", "rater_amina": "", "precheck_claude": "0"}]
    assert poc_lib.verdict(half, clean)["status"] == "incomplete"
    assert poc_lib.verdict(ok, unrated)["status"] == "incomplete"


def test_language_detector_tells_kazakh_russian_and_english_apart(sets):
    """TC-30: the automatic language check that every summary is written in the requested language."""
    for set_id, lang in (("KK", "kk"), ("RU", "ru"), ("EN", "en")):
        text = " ".join(r["strengths"] + " " + r["improvements"] for r in sets[set_id]["reviews"])
        assert poc_lib.detect_language(text) == lang
    assert poc_lib.detect_language("12345 !") == "unknown"


def test_rating_sheet_lists_every_statement_of_every_valid_output(tmp_path):
    """TC-31: the sheet for the two raters has one row per statement and skips invalid outputs."""
    records = [
        {"output_id": "EN-a-r1", "valid_json": True, "result": VALID_EN},
        {"output_id": "EN-a-r2", "valid_json": False, "result": {"summary": "fallback"}},
    ]
    rows = poc_lib.write_rating_sheet(records, tmp_path / "ratings.csv")
    assert rows == len(poc_lib.statements(VALID_EN)) == 7
    sheet = poc_lib.read_ratings(tmp_path / "ratings.csv")
    assert {r["output_id"] for r in sheet} == {"EN-a-r1"}
    assert {"rater_dana", "rater_amina", "precheck_claude"} <= set(sheet[0])
