from fastapi import APIRouter

from systemcraft.api.deps import CurrentUser
from systemcraft.domain.catalog import CATALOG, CATALOG_VERSION
from systemcraft.schemas.catalog import CatalogOut, ComponentSpecOut

router = APIRouter(prefix="/catalog", tags=["catalog"])


@router.get("/components", response_model=CatalogOut)
def list_components(_: CurrentUser):
    return CatalogOut(
        catalog_version=CATALOG_VERSION,
        components=[
            ComponentSpecOut(
                type=spec.type,
                display_name=spec.display_name,
                category=spec.category,
                description=spec.description,
                default_config=spec.default_config(),
                config_schema=spec.config_model.model_json_schema(),
            )
            for spec in CATALOG.values()
        ],
    )
