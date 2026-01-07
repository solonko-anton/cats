import httpx

CAT_API_URL = "https://api.thecatapi.com/v1/breeds"

_breeds_cache: set[str] | None = None


async def get_valid_breeds() -> set[str]:
    global _breeds_cache
    if _breeds_cache is not None:
        return _breeds_cache

    async with httpx.AsyncClient() as client:
        response = await client.get(CAT_API_URL)
        response.raise_for_status()
        breeds_data = response.json()
        _breeds_cache = {breed["name"].lower() for breed in breeds_data}
        return _breeds_cache


async def validate_breed(breed: str) -> bool:
    valid_breeds = await get_valid_breeds()
    return breed.lower() in valid_breeds
