from .build_to_sell import run_build_to_sell
from .build_to_rent import run_build_to_rent
from .value_add import run_value_add
from .land_dev import run_land_dev
from models.deal import Deal


def run_model(deal: Deal) -> dict:
    if deal.dealType == "buildToSell":
        return run_build_to_sell(deal)
    if deal.dealType == "buildToRent":
        return run_build_to_rent(deal)
    if deal.dealType == "valueAdd":
        return run_value_add(deal)
    if deal.dealType == "landDev":
        return run_land_dev(deal)
    raise ValueError(f"Unknown dealType: {deal.dealType}")