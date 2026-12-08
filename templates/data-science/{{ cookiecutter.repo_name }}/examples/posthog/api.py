"""Track selected API routes using the team's shared anonymous event contract."""

import math
from typing import Annotated

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, FiniteFloat

from examples.posthog.product_analytics import instrument_fastapi

load_dotenv()
app = FastAPI(title={{ cookiecutter.project_name | string_literal }} + " API")
instrument_fastapi(
    app,
    app_id={{ cookiecutter.repo_name | string_literal }} + "-api",
    title=app.title,
    endpoints={"/calculate"},
)


class Calculation(BaseModel):
    values: Annotated[list[FiniteFloat], Field(min_length=1, max_length=1000)]


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/calculate")
def calculate(data: Calculation):
    total = sum(data.values)
    if not math.isfinite(total):
        raise HTTPException(
            status_code=422, detail="The calculation result must be finite."
        )
    return {"total": total}
