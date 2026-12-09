"""Single source-location map for historical Git paths and current MQL5 files."""

from pathlib import Path


def repository_root(start: Path | None = None) -> Path:
    candidate = (start or Path(__file__)).resolve()
    for path in (candidate, *candidate.parents):
        if (path / ".git").exists() and (path / "README.md").is_file():
            return path
    raise RuntimeError("Cannot locate the TRB1 repository root from this source path.")


ROOT = repository_root()

# Keys are immutable historical Git paths retained by baseline commits.
# Values are current canonical repository paths. Build stages deliberately
# flatten these files into the legacy MT5 include layout where required.
MQL_SOURCE_MAP = {
    "ORB_EA.mq5": "src/mql5/experts/ORB_EA.mq5",
    "ORB_V3.mqh": "src/mql5/strategies/ORB_V3.mqh",
    "ORB_V3_Signals.mqh": "src/mql5/strategies/ORB_V3_Signals.mqh",
    "ORB_V32_Qualification.mqh": "src/mql5/strategies/ORB_V32_Qualification.mqh",
    "ORB_V3_Market.mqh": "src/mql5/market/ORB_V3_Market.mqh",
    "ORB_V3_Execution.mqh": "src/mql5/execution/ORB_V3_Execution.mqh",
    "ORB_Sizing.mqh": "src/mql5/risk/ORB_Sizing.mqh",
    "ORB_V31_Management.mqh": "src/mql5/management/ORB_V31_Management.mqh",
    "ORB_V32_Evidence.mqh": "src/mql5/telemetry/ORB_V32_Evidence.mqh",
    "ORB_Common.mqh": "src/mql5/common/ORB_Common.mqh",
    "ORB_Range_Check.mq5": "src/mql5/utilities/ORB_Range_Check.mq5",
}

EXPERIMENT_SOURCE_MAP = {
    "forward_demo/TRB1_Forward.mqh": "experiments/forward_demo/TRB1_Forward.mqh",
    "forward_demo/ORB_V42_Execution_Routing.mqh":
        "experiments/forward_demo/routing/ORB_V42_Execution_Routing.mqh",
}

MECHANICAL_INCLUDE_PATHS = {
    "ORB_EA.mq5": {
        b'<ORB_Common.mqh>': b'"../common/ORB_Common.mqh"',
        b'<ORB_Sizing.mqh>': b'"../risk/ORB_Sizing.mqh"',
        b'"ORB_V3.mqh"': b'"../strategies/ORB_V3.mqh"',
    },
    "ORB_Range_Check.mq5": {
        b'<ORB_Common.mqh>': b'"../common/ORB_Common.mqh"',
    },
    "ORB_V3.mqh": {
        b'"ORB_V3_Execution.mqh"': b'"../execution/ORB_V3_Execution.mqh"',
        b'"ORB_V31_Management.mqh"': b'"../management/ORB_V31_Management.mqh"',
        b'"ORB_V32_Evidence.mqh"': b'"../telemetry/ORB_V32_Evidence.mqh"',
    },
    "ORB_V3_Signals.mqh": {
        b'"ORB_V3_Market.mqh"': b'"../market/ORB_V3_Market.mqh"',
    },
    "ORB_V3_Execution.mqh": {
        b'"ORB_V3_Signals.mqh"': b'"../strategies/ORB_V3_Signals.mqh"',
    },
}


def source_path(historical_path: str, root: Path = ROOT) -> Path:
    """Resolve a frozen historical Git path to its current canonical file."""
    try:
        relative = MQL_SOURCE_MAP.get(historical_path)
        if relative is None:
            relative = EXPERIMENT_SOURCE_MAP[historical_path]
    except KeyError as error:
        raise KeyError(f"No canonical source mapping for {historical_path!r}.") from error
    return root / relative


def normalize_to_historical(historical_path: str, current: bytes) -> bytes:
    """Reverse documented include-only path changes for frozen-source checks."""
    for old, new in MECHANICAL_INCLUDE_PATHS.get(historical_path, {}).items():
        if current.count(new) != 1:
            raise ValueError(f"Mechanical include mapping is missing or ambiguous: {historical_path}")
        current = current.replace(new, old, 1)
    return current


def is_historical_mql_source(path: str) -> bool:
    return path in MQL_SOURCE_MAP
