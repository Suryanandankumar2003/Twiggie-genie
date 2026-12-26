"""Order-derived memory and currently safe recommendations."""

from pydantic import BaseModel, ConfigDict

from app.schemas.catalog import DishResult


class MemorySettingsIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    enabled: bool


class Favourite(BaseModel):
    name: str
    times_ordered: int


class MemoryOut(BaseModel):
    enabled: bool
    dishes: list[Favourite]
    cuisines: list[Favourite]


class Recommendation(BaseModel):
    dish: DishResult
    reason: str


class RecommendationsOut(BaseModel):
    items: list[Recommendation]
    message: str | None = None


class ContextRecommendationsOut(RecommendationsOut):
    context: str
    observed_at: str | None = None
    source: str | None = None
