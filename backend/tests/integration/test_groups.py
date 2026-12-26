"""Group invitation, participant safeguards and owner-only checkout."""

import pytest
from fastapi.testclient import TestClient

from tests.api_support import bearer, error_code
from tests.cart_support import JAIN_THALI, MASALA_DOSA, PEANUT_DOSA, add, clear, remove, shopper
from tests.order_support import place, placed, previewed


@pytest.mark.parametrize("empty_by", ["clear", "remove"])
def test_emptying_prepared_group_releases_personal_cart(cat: TestClient, empty_by: str) -> None:
    owner = shopper(cat, diet="veg", budget=900)
    headers = bearer(owner)
    group = cat.post("/api/groups", json={"max_total": 800}, headers=headers).json()
    path = f"/api/groups/{group['id']}"
    assert cat.post(f"{path}/items", json={"dish_id": JAIN_THALI}, headers=headers).is_success
    preview = cat.post(f"{path}/prepare", headers=headers).json()["preview"]
    if empty_by == "clear":
        assert clear(cat, owner).is_success
    else:
        assert remove(cat, owner, preview["cart"]["items"][0]["id"]).is_success
    assert not place(cat, owner, preview["confirmation_id"]).is_success
    assert add(cat, owner, MASALA_DOSA).is_success
    personal = previewed(cat, owner)
    assert [i["dish_id"] for i in personal["cart"]["items"]] == [MASALA_DOSA]
    assert cat.get("/api/orders", headers=headers).json()["orders"] == []
    assert clear(cat, owner).is_success
    again = cat.post(f"{path}/prepare", headers=headers).json()["preview"]
    assert again["confirmation_id"] != preview["confirmation_id"]
    assert [i["dish_id"] for i in again["cart"]["items"]] == [JAIN_THALI]


def test_group_membership_food_rules_budget_and_owner_confirmation(cat: TestClient) -> None:
    owner = shopper(cat, diet="veg", budget=900)
    guest = shopper(cat, diet="jain", allergens=["peanuts"], budget=900)
    outsider = shopper(cat)
    created = cat.post("/api/groups", json={"max_total": 800}, headers=bearer(owner))
    assert created.status_code == 201, created.text
    group = created.json()
    group_id = group["id"]
    invite_token = group["invite_url"].split("invite=", 1)[1]
    path = f"/api/groups/{group_id}"

    assert cat.get(path).status_code == 401
    assert (cat.get(path, headers=bearer(outsider)).status_code) == 404
    wrong = cat.post(f"{path}/join", json={"invite_token": "x" * 43}, headers=bearer(guest))
    assert (wrong.status_code, error_code(wrong)) == (404, "group_not_found")
    joined = cat.post(f"{path}/join", json={"invite_token": invite_token}, headers=bearer(guest))
    assert joined.status_code == 200, joined.text

    unsafe = cat.post(f"{path}/items", json={"dish_id": MASALA_DOSA}, headers=bearer(guest))
    assert (unsafe.status_code, error_code(unsafe)) == (422, "dish_not_permitted")
    peanut = cat.post(f"{path}/items", json={"dish_id": PEANUT_DOSA}, headers=bearer(guest))
    assert (peanut.status_code, error_code(peanut)) == (422, "dish_not_permitted")
    allowed = cat.post(f"{path}/items", json={"dish_id": JAIN_THALI}, headers=bearer(guest))
    assert allowed.status_code == 200, allowed.text
    assert allowed.json()["lines"][0]["added_by_user_id"] != group["owner_id"]
    assert allowed.json()["total"] <= 800

    denied = cat.post(f"{path}/prepare", headers=bearer(guest))
    assert (denied.status_code, error_code(denied)) == (403, "group_owner_required")
    assert cat.get("/api/orders", headers=bearer(owner)).json()["orders"] == []

    prepared = cat.post(f"{path}/prepare", headers=bearer(owner))
    assert prepared.status_code == 200, prepared.text
    preview = prepared.json()["preview"]
    assert preview["cart"]["items"][0]["dish_id"] == JAIN_THALI
    assert cat.get("/api/orders", headers=bearer(owner)).json()["orders"] == []
    order = placed(cat, owner, preview["confirmation_id"])
    assert order["items"][0]["dish_id"] == JAIN_THALI
    assert cat.get(f"/api/orders/{order['reference']}", headers=bearer(guest)).status_code == 404


def test_group_rechecks_profile_at_checkout(cat: TestClient) -> None:
    owner = shopper(cat, diet="veg", budget=500)
    guest = shopper(cat, diet="veg", budget=500)
    group = cat.post("/api/groups", json={"max_total": 500}, headers=bearer(owner)).json()
    path = f"/api/groups/{group['id']}"
    token = group["invite_url"].split("invite=", 1)[1]
    assert (
        cat.post(f"{path}/join", json={"invite_token": token}, headers=bearer(guest)).status_code
        == 200
    )
    assert (
        cat.post(f"{path}/items", json={"dish_id": MASALA_DOSA}, headers=bearer(guest)).status_code
        == 200
    )
    assert (
        cat.patch("/api/profile", json={"allergens": ["dairy"]}, headers=bearer(guest)).status_code
        == 200
    )
    result = cat.post(f"{path}/prepare", headers=bearer(owner))
    assert (result.status_code, error_code(result)) == (422, "dish_not_permitted")
    assert cat.get("/api/orders", headers=bearer(owner)).json()["orders"] == []


def test_group_rechecks_participant_after_preview_before_placement(cat: TestClient) -> None:
    owner = shopper(cat, diet="veg", budget=500)
    guest = shopper(cat, diet="veg", budget=500)
    group = cat.post("/api/groups", json={"max_total": 500}, headers=bearer(owner)).json()
    path = f"/api/groups/{group['id']}"
    token = group["invite_url"].split("invite=", 1)[1]
    assert (
        cat.post(f"{path}/join", json={"invite_token": token}, headers=bearer(guest)).status_code
        == 200
    )
    assert (
        cat.post(f"{path}/items", json={"dish_id": MASALA_DOSA}, headers=bearer(guest)).status_code
        == 200
    )
    prepared = cat.post(f"{path}/prepare", headers=bearer(owner))
    assert prepared.status_code == 200, prepared.text
    confirmation = prepared.json()["preview"]["confirmation_id"]
    assert (
        cat.patch("/api/profile", json={"allergens": ["dairy"]}, headers=bearer(guest)).status_code
        == 200
    )
    refused = place(cat, owner, confirmation)
    assert (refused.status_code, error_code(refused)) == (422, "dish_not_permitted")
    assert cat.get("/api/orders", headers=bearer(owner)).json()["orders"] == []


def test_group_budget_uses_payable_total_and_invite_expires(cat: TestClient, set_now) -> None:
    owner = shopper(cat, budget=300)
    guest = shopper(cat, budget=300)
    group = cat.post("/api/groups", json={"max_total": 250}, headers=bearer(owner)).json()
    path = f"/api/groups/{group['id']}"
    token = group["invite_url"].split("invite=", 1)[1]
    assert (
        cat.post(f"{path}/join", json={"invite_token": token}, headers=bearer(guest)).status_code
        == 200
    )
    response = cat.post(
        f"{path}/items", json={"dish_id": MASALA_DOSA, "quantity": 2}, headers=bearer(guest)
    )
    assert (response.status_code, error_code(response)) == (422, "group_budget_exceeded")
    from datetime import timedelta

    from tests.catalog_support import AT_LUNCH

    set_now(AT_LUNCH + timedelta(hours=2))
    expired = cat.post(f"{path}/join", json={"invite_token": token}, headers=bearer(guest))
    assert (expired.status_code, error_code(expired)) == (409, "group_closed")
