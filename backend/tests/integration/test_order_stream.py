"""Order SSE uses the caller's own bearer and timeline IDs."""

from datetime import timedelta

from fastapi.testclient import TestClient

from tests.api_support import bearer, error_code
from tests.cart_support import MASALA_DOSA, add, ok, shopper
from tests.catalog_support import AT_LUNCH
from tests.order_support import placed, previewed


def test_order_events_require_owner_and_emit_typed_snapshot(cat: TestClient, set_now) -> None:
    owner = shopper(cat)
    stranger = shopper(cat)
    ok(add(cat, owner, MASALA_DOSA, 1))
    reference = placed(cat, owner, previewed(cat, owner)["confirmation_id"])["reference"]
    path = f"/api/orders/{reference}/events"

    assert cat.get(path).status_code == 401
    wrong = cat.get(path, headers=bearer(stranger))
    assert (wrong.status_code, error_code(wrong)) == (404, "order_not_found")

    # Keep this stream finite after the clock became injectable for reconnects.
    set_now(AT_LUNCH + timedelta(hours=2))
    response = cat.get(path, headers=bearer(owner))
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert "event: order_status" in response.text
    assert f'"reference": "{reference}"' in response.text
    assert "id: 5" in response.text  # simulated order reaches delivered at the test's real clock


def test_order_events_reject_bad_cursor(cat: TestClient) -> None:
    token = shopper(cat)
    response = cat.get(
        "/api/orders/TG-00000000/events", headers={**bearer(token), "Last-Event-ID": "-1"}
    )
    assert response.status_code == 422
