import copy
import json

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

import core
import ui
from components.stage import (BEATS, FOREST_LIMIT, HERE, LAST, NAV, SLOGAN, chart_payload, fact_text,
                              forest_people,
                              load_story_facts, stage_data, story, story_uid, threshold_table)


def dumps(x):
    return json.dumps(x, ensure_ascii=False)


@pytest.fixture(scope="module")
def d():
    return stage_data(story_uid())


def test_story_follows_nav_order(d):
    scenes = story(d)
    assert [s["nav"] for s in scenes] == list(NAV)
    assert [s["id"] for s in scenes] == ["title", "data", "label", "models", "features", "threshold", "notify", "again"]
    assert len(scenes) == 8 and LAST == 7
    assert BEATS == (1, 1, 2, 3, 2, 1, 1, 1)
    assert sum(BEATS[:LAST]) == 11


def test_slogan_keeps_approved_head_and_subtitle(d):
    assert story(d)[0]["slogan"] == SLOGAN
    assert SLOGAN["head"] == "포기하기 전에,\n킵고가 한 번 더"
    assert SLOGAN["sub"] == "이탈 예측 모델이 위험한 날을 찾고, 킵고가 그날 저녁 먼저 말을 걸어요."


def test_story_numbers_come_from_core(d):
    uid = story_uid()
    record_prob = core.answers_from_user(uid)["record_prob"]
    assert d["example"]["uid"] == uid and d["example"]["record_prob"] == record_prob
    scenes = story(d)
    plus = next(w for w in d["example"]["what_if"] if w["id"] == "today_plus_one")
    assert set(scenes[0]) == {"id", "nav", "slogan"}
    assert scenes[5]["hero"] == "38%"
    assert scenes[6]["hero"] == f"{core.metrics_at(.38)['caught']:,}명" == "4,751명"
    assert scenes[7]["hero"] == ui.pct(plus["prob"] - plus["delta"])
    assert d["example"]["what_if"] == core.what_if(d["example"]["answers"])


def test_story_follows_data(d):
    new = copy.deepcopy(d)
    new["threshold"] = 0.425
    new["initial_metrics"].update(recall=0.4321, caught=3210)
    old_s, new_s = story(d), story(new)
    assert new_s[5]["hero"] == old_s[5]["hero"] == "38%"
    assert ui.pct(new["threshold"]) in new_s[5]["q"] and new_s[5]["q"] != old_s[5]["q"]
    for v in ("3,210명", ui.pct(0.4321)):
        assert v in dumps(new_s[6]) and v not in dumps(old_s[6])


def test_funnel_and_balance_use_the_published_values(d):
    facts = load_story_facts()
    funnel, label = facts["data"], facts["label"]
    assert [funnel[k]["value"] for k in ("raw_records", "learners", "cohort")] == [12854226, 115222, 59792]
    assert story(d)[1]["hero"] == funnel["cohort"]["display"]
    assert label["churn_share"]["value"] == 57.6 and story(d)[2]["hero"] == label["churn_share"]["display"]
    changed = copy.deepcopy(facts)
    changed["data"]["cohort"].update(value=127, display="127명")
    assert story(d, changed)[1]["hero"] == "127명"


def test_stage_data_is_json_ready(d):
    json.dumps(d, allow_nan=False)
    json.dumps(story(d), allow_nan=False)
    curve = threshold_table(core.load_val())
    assert d["example"]["what_if"] and [p["t"] for p in curve] == [i/100 for i in range(5, 96)]
    for point in curve:
        assert point == {"t": point["t"], **core.metrics_at(point["t"])}
    assert d["initial_metrics"] == core.metrics_at(.38)


def test_presentation_cut_is_the_model_threshold(d):
    assert d["initial_cut"] == core.load_meta()["threshold"] == 0.38


def test_no_em_dash_on_screen(d):
    assert "\u2014" not in dumps(story(d))
    for name in ("stage.js", "nav.js"):
        assert "\u2014" not in (HERE / name).read_text(encoding="utf-8")


def test_missing_facts_keep_every_scene_usable(d):
    scenes = story(d, {})
    assert len(scenes) == 8 and all(s["q"] for s in scenes[1:])
    assert all(isinstance(s["visual"], dict) for s in scenes[1:3])
    assert fact_text({"value": None}) == fact_text({}) == "미집계"
    assert fact_text({"value": 0, "display": "0회"}) == "0회"
    assert "TODO" not in dumps(scenes) and "None" not in dumps(scenes)


def test_all_analysis_numbers_have_sources():
    def check(node):
        if isinstance(node, dict):
            for k, v in node.items():
                if type(v) in (int, float):
                    assert k == "value" and node.get("source") and node["display"]
                else:
                    check(v)
        elif isinstance(node, list):
            for v in node:
                check(v)
        else:
            assert type(node) not in (int, float)
    check(load_story_facts())


def test_beeswarm_rounds_each_point_only_for_the_feature_scene(d):
    facts = json.loads((HERE.parent / "chart_facts.json").read_text(encoding="utf-8"))
    assert set(facts).isdisjoint(load_story_facts())
    payload = chart_payload(4)
    assert payload["gain"] == facts["gain"]
    assert len(payload["gain"]["rows"]) == len(payload["shap"]["means"]) == 18
    source = facts["shap"]
    points = payload["shap"]["points"]
    assert len(points) == source["sample_size"] * len(source["means"]) == 10800
    for p, raw in zip(points, source["points"]):
        assert p == {**raw, "value": round(raw["value"], 3) if raw["value"] is not None else None,
                     "shap": round(raw["shap"], 3)}
    assert len({p["row_id"] for p in points}) == 600
    assert "user_id" not in dumps(points)
    feature_story = story(d, chart_facts=payload)[4]
    assert feature_story["hero"] == f"{payload['gain']['rows'][0]['gain_percent']:.1f}%"
    assert "LightGBM Optuna" in feature_story["gain_source"] and "(%)" in feature_story["gain_source"]
    assert "LightGBM Optuna" in feature_story["shap_source"] and "로그 오즈" in feature_story["shap_source"]
    # Both charts come from the representative; only the top feature agrees between gain and SHAP.
    gain_top = [r["feature"] for r in payload["gain"]["rows"][:2]]
    shap_top = [m["feature"] for m in payload["shap"]["means"][:2]]
    assert gain_top[0] == shap_top[0] == "n_active_days" and gain_top != shap_top
    assert feature_story["agree"] == "같은 모델 · 다른 방법,\n1위는 같아요."
    assert "shap" not in chart_payload(3)
    assert all(chart_payload(i) == {} for i in (0, 1, 2, 5, 6, 7))


def test_unavailable_chart_file_preserves_the_text_fallback(tmp_path, d):
    for i in (3, 4):
        payload = chart_payload(i, tmp_path / "absent.json")
        assert payload == {} and story(d, chart_facts=payload)[i]["q"]


def _scene_app():
    import streamlit as st

    from components.stage import init_scene

    init_scene()
    st.write(st.session_state["scene"])


@pytest.mark.parametrize("raw, want, url", [
    ("3", 3, "3"), ("abc", 0, "0"), ("99", 7, "7"), ("-2", 0, "0"), ("", 0, "0"), ("2.0", 0, "0"), (None, 0, None),
])
def test_init_scene_from_query(raw, want, url):
    at = AppTest.from_function(_scene_app, default_timeout=30)
    if raw is not None:
        at.query_params["scene"] = raw
    at.run()
    assert not at.exception
    assert at.session_state["scene"] == want
    assert at.query_params.get("scene") == url


def test_init_scene_keeps_existing_state():
    at = AppTest.from_function(_scene_app, default_timeout=30)
    at.session_state["scene"] = 4
    at.query_params["scene"] = "1"
    at.run()
    assert at.session_state["scene"] == 4


def test_completed_answers_preserve_record_prediction(d):
    ex = d["example"]
    edited = {**ex["answers"], "counts": [10, 10, 3], "slots": list(range(6))}
    updated = stage_data(ex["uid"], edited)["example"]
    assert ex["record_prob"] == updated["record_prob"] == core.answers_from_user(ex["uid"])["record_prob"]
    assert updated["answers"] == edited and updated["what_if"] == core.what_if(edited)
    assert updated["what_if"] != ex["what_if"]


def test_one_learner_timeline_preserves_sessions_and_privacy():
    label = load_story_facts()["label"]
    a, b = label["learners"]
    assert [a["name"], b["name"]] == ["학습자 A", "학습자 B"]
    assert "user_id" not in dumps(label) and "uid_internal" not in dumps(label)
    assert label["window_end"]["value"] - label["reference"]["value"] == label["window_days"]["value"] * 86400
    for person, before, after in [(a, 1, 0), (b, 6, 5)]:
        hours = [event["value"] for event in person["events"]]
        assert sum(x < 0 for x in hours) == person["before"]["value"] == before
        assert sum(0 <= x <= 96 for x in hours) == person["after"]["value"] == after
        assert person["churn"]["value"] == (after == 0)
        assert all(event["source"].startswith("facts-r15-timeline.json#/") for event in person["events"])


def test_modeling_a_history_and_final_model_use_the_same_holdout(d):
    payload = chart_payload(3)
    scenes = story(d, chart_facts=payload)
    comp = payload["model_comparison"]
    assert payload["team_split"]["val_n"] == 8969
    assert payload["team_split"]["threshold"] == .5
    # modeling_rules §4 (06#cell=13): rank at each model's own F1-max threshold; within 0.01 F1, higher recall wins.
    rows = payload["selection"]["rows"]
    top = max(r["val_f1"] for r in rows)
    chosen = max((r for r in rows if r["val_f1"] >= top - 0.01), key=lambda r: r["val_recall"])
    assert chosen["model"] == payload["selection"]["chosen"] == "LightGBM Optuna" and chosen["threshold"] == 0.42
    assert scenes[3]["q"] == "MLP·LightGBM 중 1위는 LightGBM Optuna예요"
    assert scenes[3]["hero"] == f"{chosen['val_f1']:.4f}" == "0.7792"
    assert scenes[3]["caption"] == "팀 검증 8,969명 · 모델별 F1 최대\nF1 0.01 안에서 재현율이 가장 높아요"
    assert scenes[3]["policy"] == "앱 탑재 모델 · Gradient Boosting · 기준 0.38"
    meta = core.load_meta()
    assert [(r["model"], r["threshold"], r["f1"]) for r in meta["experiments"] if r["note"].startswith("modeling_a/")] == [
        (r["model"], r["threshold"], r["val_f1"]) for r in sorted(rows, key=lambda r: -r["val_f1"])]
    assert meta["selection"]["chosen"] == d["model"] == "Gradient Boosting"
    assert next(r for r in comp["boosting"]["rows"] if r["id"] == "A-17")["val_f1"] == 0.7683
    assert scenes[5]["split_note"] == "팀 분할 70/15/15 · 검증 8,969명 · Gradient Boosting · 기준 0.38 (검증 F1 최대)"
    for i in (6, 7):
        assert scenes[i]["source"].startswith("Gradient Boosting · ")


def test_stage_sources_have_no_example_numbers():
    for name in ("stage.js", "stage.py"):
        src = (HERE / name).read_text(encoding="utf-8")
        for v in ("81.5", "76.1", "59.4", "33%", "60%"):
            assert v not in src, (name, v)


def test_forest_represents_actual_validation_groups():
    val = core.load_val()
    people = forest_people(val)
    assert len(people) == FOREST_LIMIT and people == forest_people(val)
    actual = set(zip(val.prob, val.churn.astype(bool)))
    assert all((p["p"], p["churn"]) in actual for p in people)
    strata = lambda p, churn: (min(9, int(p*10)), bool(churn))
    assert {strata(p["p"], p["churn"]) for p in people} == {strata(*pair) for pair in actual}


def test_forest_keeps_a_single_tied_learner():
    val = pd.DataFrame({"prob": [.1] * 999 + [.5], "churn": [0] * 999 + [1]})
    assert {"p": .5, "churn": True} in forest_people(val)
    table = {p["t"]: p for p in threshold_table(val)}
    assert table[.5]["caught"] == table[.5]["flagged"] == 1
    assert table[.51]["flagged"] == 0 and table[.51]["precision"] is None
    assert table[.5]["false_alarm"] == 0 and table[.51]["missed"] == 1


@pytest.mark.parametrize(("base", "after", "level", "movement"), [
    (.8, .6, "아직 기준", "내려갔어요"), (.8, .4, "아래", "내려갔어요"),
    (.4, .5, "이상", "올라갔어요"), (.3, .3, "아래", "그대로예요"),
])
def test_dawn_uses_unrounded_scenario_and_inclusive_threshold(d, base, after, level, movement):
    changed = copy.deepcopy(d)
    changed["threshold"] = .5
    plus = next(w for w in changed["example"]["what_if"] if w["id"] == "today_plus_one")
    plus.update(prob=after, delta=after - base)
    scene = story(changed)[7]
    assert scene["hero"] == ui.pct(base)
    assert level in scene["a_after"] and movement in scene["a_after"]
