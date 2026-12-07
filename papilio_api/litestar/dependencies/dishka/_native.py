try:
    from dishka.integrations.litestar import (
        DishkaRouter,
        FromDishka,
        LitestarProvider,
        inject,
        setup_dishka,
    )
except ModuleNotFoundError as error:
    if error.name != "dishka":
        raise
    raise ModuleNotFoundError(
        "Install papilio-api[litestar-dishka] to use Dishka with Litestar.", name=error.name
    ) from error

__all__ = ["DishkaRouter", "FromDishka", "LitestarProvider", "inject", "setup_dishka"]
