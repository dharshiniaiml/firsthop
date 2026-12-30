"""HTTP API. Needs DATABASE_URL and FIRSTHOP_API_KEY in the environment."""
import hmac
import os
from datetime import datetime, timezone

import psycopg
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from . import service

app = FastAPI(title="FirstHop", description="Trace disputed money and hold only that money.")


def check_key(x_api_key: str = Header(default="")):
    expected = os.environ.get("FIRSTHOP_API_KEY", "")
    if not expected or not hmac.compare_digest(x_api_key.encode(), expected.encode()):
        raise HTTPException(401, "Missing or wrong API key.")


def db():
    with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True) as conn:
        yield conn


class HoldRequest(BaseModel):
    account_id: str
    approved_by: str = Field(min_length=1, description="The officer who approved this hold")


@app.get("/complaints/{complaint_id}/plan", dependencies=[Depends(check_key)])
def get_plan(complaint_id: str, conn=Depends(db)):
    try:
        return service.plan(conn, complaint_id, datetime.now(timezone.utc))
    except KeyError:
        raise HTTPException(404, "Complaint not found.")


@app.post("/complaints/{complaint_id}/holds", status_code=201, dependencies=[Depends(check_key)])
def post_hold(complaint_id: str, body: HoldRequest, conn=Depends(db)):
    try:
        return service.place_hold(conn, complaint_id, body.account_id, body.approved_by,
                                  datetime.now(timezone.utc))
    except KeyError:
        raise HTTPException(404, "Complaint not found.")
    except service.Conflict as e:
        raise HTTPException(409, str(e))
