"""Read-only simulated Flagsmith fixture for the public FlagGuard demo."""
from __future__ import annotations
from flagguard.flagsmith_client import ExperimentResult, FlagsmithNotFoundError, FlagState, InvalidEnvironmentError, VariantOption

class DemoFlagsmithClient:
    """Fixture adapter: no network access and deliberately no write methods."""
    PROJECT_LABEL = "FlagGuard Demo Sandbox (simulated)"
    is_simulated = True

    def __init__(self, scenario: str = "review") -> None:
        if scenario not in {"ready", "review", "blocked"}:
            raise ValueError("Unknown demo scenario.")
        self.scenario = scenario

    @staticmethod
    def _environment(name: str) -> str:
        aliases = {"development":"Development","dev":"Development","staging":"Development","production":"Production","prod":"Production"}
        try:
            return aliases[name.strip().lower()]
        except KeyError as exc:
            raise InvalidEnvironmentError(f"'{name}' is not an environment in the demo sandbox.") from exc

    def get_flag_state(self, flag_name: str, environment_name: str, project=None) -> FlagState:
        environment = self._environment(environment_name)
        if self.scenario == "blocked" or flag_name.lower() == "nonexistent_flag":
            raise FlagsmithNotFoundError(
                f"'{flag_name}' was not found in the selected simulated '{environment}' environment (fixture: {self.scenario.upper()})."
            )
        if self.scenario == "ready":
            return FlagState(feature=flag_name, environment=environment, type="boolean", enabled=True, value=None, variants=[])
        development = environment == "Development"
        return FlagState(
            feature=flag_name, environment=environment, type="multivariate",
            enabled=development, value="control" if development else '"control"',
            variants=[VariantOption(id=38380,key="one_click_checkout",value="one_click_checkout",weight=50.0)],
        )

    def get_experiment_results(self, feature_name: str, environment_name: str, project=None, feature_id=None) -> ExperimentResult:
        environment = self._environment(environment_name)
        if self.scenario == "ready":
            return ExperimentResult(feature=feature_name,environment=environment,available=False,status="NO_DATA",note="The simulated standard flag has no active experiment.")
        return ExperimentResult(feature=feature_name,environment=environment,available=False,status="UNAVAILABLE",note="Experiment metrics are intentionally unavailable in this simulated scenario.")
