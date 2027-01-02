from pydantic import BaseModel


class ComponentSpecOut(BaseModel):
    type: str
    display_name: str
    category: str
    description: str
    default_config: dict
    config_schema: dict


class CatalogOut(BaseModel):
    catalog_version: str
    components: list[ComponentSpecOut]
