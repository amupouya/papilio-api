try:
    from dishka.integrations.fastapi import (
        DishkaRoute,
        DishkaSyncRoute,
        FromDishka,
        inject,
        setup_dishka,
    )
except ModuleNotFoundError as error:
    if error.name != "dishka":
        raise
    raise ModuleNotFoundError(
        "Install papilio-api[fastapi-dishka] to use Dishka with FastAPI.",
        name=error.name,
    ) from error

__all__ = ["DishkaRoute", "DishkaSyncRoute", "FromDishka", "inject", "setup_dishka"]
