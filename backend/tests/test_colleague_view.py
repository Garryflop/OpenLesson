from conftest import World


def test_colleague_sees_only_the_public_status(client, db, world):
    lesson = world.lesson(days_ahead=14)
    assert lesson.status == "scheduled"

    mine = client.get(f"/api/lessons/{lesson.id}", headers=World.auth(world.teacher)).json()
    assert mine["status"] == "scheduled"
    assert mine["materials_deadline"] and mine["materials"] == {"presentation": False, "plan": False}

    for manager in (world.admin, world.dean):
        assert client.get(f"/api/lessons/{lesson.id}", headers=World.auth(manager)).json()["status"] == "scheduled"

    other = client.get(f"/api/lessons/{lesson.id}", headers=World.auth(world.obs1)).json()
    assert other["status"] == "planned"
    assert other["status_label"] == "Запланировано"
    assert other["materials_deadline"] is None and other["original_deadline"] is None
    assert other["materials"] == {"presentation": None, "plan": None}


def test_status_filter_does_not_reveal_a_missed_deadline(client, db, world):
    late = world.lesson(days_ahead=5)
    late.status = "violation"
    on_time = world.lesson(days_ahead=6)
    db.commit()

    r = client.get("/api/lessons", headers=World.auth(world.obs1), params={"status": "violation"})
    assert {l["id"] for l in r.json()} == {late.id, on_time.id}
    assert {l["status"] for l in r.json()} == {"planned"}

    r = client.get("/api/lessons", headers=World.auth(world.admin), params={"status": "violation"})
    assert [(l["id"], l["status"]) for l in r.json()] == [(late.id, "violation")]


def test_colleague_learns_that_a_lesson_is_annulled_but_not_why(client, db, world):
    lesson = world.lesson(days_ahead=5)
    lesson.status = "annulled"
    lesson.annul_reason = "Материалы не загружены в срок"
    db.commit()

    other = client.get(f"/api/lessons/{lesson.id}", headers=World.auth(world.obs1)).json()
    assert other["status"] == "annulled" and other["annul_reason"] is None
    mine = client.get(f"/api/lessons/{lesson.id}", headers=World.auth(world.teacher)).json()
    assert mine["annul_reason"] == "Материалы не загружены в срок"
