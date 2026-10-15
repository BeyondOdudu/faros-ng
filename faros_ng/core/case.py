"""Case input schema for evaluate_case().

Every engineering input is a Quantity (value + evidence class + missingness) or a
tri-state gate, so the engine can refuse rather than guess.

Author: Oduduabasi Uwah (FAROS-NG)
"""
from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field

from .evidence import EvidenceClass, OperatingMode
from .schemas import Quantity


class Strict(BaseModel):
    """Unknown keys are refused, so nothing (e.g. coordinates) can ride along unseen in an upload."""

    model_config = ConfigDict(extra="forbid")


class Tri(str, Enum):
    PASS = "pass"
    UNKNOWN = "unknown"
    FAIL = "fail"


class GateInput(Strict):
    state: Tri = Tri.UNKNOWN
    evidence: EvidenceClass = EvidenceClass.ASSUMED
    note: str | None = None


class FlareDuty(str, Enum):
    ROUTINE = "routine"
    MAINTENANCE = "maintenance"
    PROCESS_UPSET = "process_upset"
    EMERGENCY = "emergency"
    PURGE = "purge"
    PILOT = "pilot"
    UNKNOWN = "unknown"


class FlareStream(Strict):
    name: str
    duty: FlareDuty
    flow: Quantity  # MMscfd
    duty_evidence: EvidenceClass = EvidenceClass.ASSUMED


class AssetContext(str, Enum):
    DEEPWATER_FPSO = "deepwater_fpso"
    SHALLOW_WATER = "shallow_water"
    ONSHORE = "onshore"
    UNKNOWN = "unknown"


class RouteId(str, Enum):
    # Deepwater FPSO family
    FUEL_GAS_SUBSTITUTION = "fuel_gas_substitution"
    EXPORT_TIE_IN = "export_tie_in"
    GAS_REINJECTION = "gas_reinjection"
    # Enabler (never ranked as a destination)
    LP_FLARE_GAS_RECOVERY = "lp_flare_gas_recovery"
    # Onshore / shallow-water transferability
    PIPELINE = "pipeline"
    GAS_TO_POWER = "gas_to_power"
    CNG = "cng"
    MINI_LNG = "mini_lng"
    LPG_NGL = "lpg_ngl"


class RouteInput(Strict):
    route: RouteId
    destination_available: GateInput = Field(default_factory=GateInput)
    gas_specification_known: GateInput = Field(default_factory=GateInput)
    compression_power_sufficient: GateInput = Field(default_factory=GateInput)
    space_weight_verified: GateInput = Field(default_factory=GateInput)
    reservoir_acceptance: GateInput | None = None  # reinjection only
    demand: Quantity  # destination demand / acceptance limit, MMscfd
    capex_musd: Quantity
    opex_musd_per_year: Quantity
    benefit_basis: str  # the single valuation basis for this route's molecules
    fuel_value_usd_per_mmbtu: Quantity


class SafetyGates(Strict):
    """Non-compensatory: any FAIL rejects, any UNKNOWN blocks economics."""

    safe_bypass_to_flare_retained: GateInput = Field(default_factory=GateInput)
    emergency_relief_capacity_unaffected: GateInput = Field(default_factory=GateInput)
    purge_and_pilot_retained: GateInput = Field(default_factory=GateInput)
    oxygen_ingress_controlled: GateInput = Field(default_factory=GateInput)


class VerificationGates(Strict):
    flare_duty_classification_verified: GateInput = Field(default_factory=GateInput)
    routine_flow_basis_verified: GateInput = Field(default_factory=GateInput)


class RecoveryParameters(Strict):
    capture_efficiency: Quantity  # eta_c, fraction
    fgr_capacity_mmscfd: Quantity  # C_FGR
    conditioning_efficiency: Quantity  # eta_p, fraction delivered after conditioning
    availability: Quantity  # fraction of year, applied once to annual delivered volume
    lhv_recovered_btu_scf: Quantity
    lhv_reference_btu_scf: Quantity
    recovery_power_kw_per_mmscfd: Quantity
    power_cost_usd_per_mwh: Quantity


class FinanceParameters(Strict):
    discount_rate: Quantity
    project_life_years: int = 10
    capex_year0_fraction: float = 1.0


class CaseInput(Strict):
    case_id: str
    title: str
    mode: OperatingMode
    asset_context: AssetContext
    description: str = ""
    streams: list[FlareStream]
    safety: SafetyGates
    verification: VerificationGates
    recovery: RecoveryParameters
    finance: FinanceParameters
    routes: list[RouteInput]
    stress_low_high: dict[str, tuple[float, float]] = Field(
        default_factory=dict,
        description=("Parameter -> (adverse multiplier, favourable multiplier) applied to each route's own base "
                     "value for stress cases, tornado and decision thresholds. Fractions are clipped to [0, 1]."))
