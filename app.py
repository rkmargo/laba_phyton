import json
import os
from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, StrictInt

from inventory import Inventory, ReservationError

DEFAULT_CONFIG = Path(__file__).parent / "examples" / "config.json"
ID_PATTERN = r"^[A-Za-z0-9_-]+$"

ERROR_STATUS = {
    "duplicate_id": 409,
    "unknown_sku": 404,
    "invalid_quantity": 422,
    "insufficient_stock": 409,
    "not_active": 404,
}


class ReservationIn(BaseModel):
    id: str = Field(pattern=ID_PATTERN)
    sku: str
    quantity: StrictInt


def load_config(path: str | Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def create_app(inventory: Inventory | None = None) -> FastAPI:
    if inventory is None:
        config_path = os.environ.get("APP_CONFIG", str(DEFAULT_CONFIG))
        inventory = Inventory(load_config(config_path)["stock"])

    api = FastAPI(title="Последняя коробка")

    @api.exception_handler(ReservationError)
    async def business_error_handler(_: Request, exc: ReservationError):
        return JSONResponse(
            status_code=ERROR_STATUS[exc.code], content={"detail": exc.code}
        )

    @api.post("/reservations", status_code=201)
    def create_reservation(body: ReservationIn):
        reservation_id = inventory.reserve(body.id, body.sku, body.quantity)
        return {"id": reservation_id}

    @api.delete("/reservations/{reservation_id}", status_code=204)
    def cancel_reservation(reservation_id: str):
        inventory.cancel(reservation_id)
        return Response(status_code=204)

    @api.get("/state")
    def get_state():
        return inventory.state()

    return api


app = create_app()
