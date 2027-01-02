"""Centralized, conservative runtime and cost configuration.

All live calls are opt-in.  The project intentionally keeps this module free of
Anthropic imports so local tests never contact a paid service.
"""
from dataclasses import dataclass
import os
from pathlib import Path


def load_dotenv(path='.env'):
    if not os.path.exists(path):
        return
    with open(path, encoding='utf-8') as handle:
        for raw in handle:
            line = raw.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            key, value = line.split('=', 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_dotenv()


@dataclass(frozen=True)
class Settings:
    anthropic_model: str = "claude-haiku-5-5"
    managed_agents_model: str = "claude-haiku-5-5"
    evaluator_model: str = "claude-haiku-5-5"
    max_run_cost_usd: float = 0.05
    max_experiment_cost_usd: float = 0.25
    total_project_budget_usd: float = 5.00
    max_agent_iterations: int = 8
    max_output_tokens: int = 2048
    enable_live_api_tests: bool = False
    allow_expensive_models: bool = False
    max_requests_per_run: int = 8

    @classmethod
    def from_env(cls):
        def flag(name, default):
            return os.getenv(name, str(default)).lower() in {"1", "true", "yes", "on"}

        return cls(
            anthropic_model=os.getenv("ANTHROPIC_MODEL", cls.anthropic_model),
            managed_agents_model=os.getenv("MANAGED_AGENTS_MODEL", cls.managed_agents_model),
            evaluator_model=os.getenv("EVALUATOR_MODEL", cls.evaluator_model),
            max_run_cost_usd=float(os.getenv("MAX_RUN_COST_USD", cls.max_run_cost_usd)),
            max_experiment_cost_usd=float(os.getenv("MAX_EXPERIMENT_COST_USD", cls.max_experiment_cost_usd)),
            total_project_budget_usd=float(os.getenv("TOTAL_PROJECT_BUDGET_USD", cls.total_project_budget_usd)),
            max_agent_iterations=int(os.getenv("MAX_AGENT_ITERATIONS", cls.max_agent_iterations)),
            max_output_tokens=int(os.getenv("MAX_OUTPUT_TOKENS", cls.max_output_tokens)),
            enable_live_api_tests=flag("ENABLE_LIVE_API_TESTS", cls.enable_live_api_tests),
            allow_expensive_models=flag("ALLOW_EXPENSIVE_MODELS", cls.allow_expensive_models),
            max_requests_per_run=int(os.getenv("MAX_REQUESTS_PER_RUN", cls.max_requests_per_run)),
        )


CHEAP_MODEL = "claude-haiku-5-5"


def validate_model(model, settings=None):
    settings = settings or Settings.from_env()
    if model != CHEAP_MODEL and not settings.allow_expensive_models:
        raise ValueError(
            f"Model {model!r} is blocked by cost policy. Set ALLOW_EXPENSIVE_MODELS=true "
            "only after explicit approval."
        )


def estimate_cost(input_tokens, output_tokens, model=CHEAP_MODEL):
    """Estimate Claude Platform token cost in USD for the default short prompt tier."""
    validate_model(model)
    return round((input_tokens * 0.10 + output_tokens * 0.50) / 1_000_000, 8)


class BudgetExceeded(ValueError):
    pass


class CostController:
    def __init__(self, settings=None, spent_usd=0.0):
        self.settings = settings or Settings.from_env()
        self.spent_usd = float(spent_usd)

    def authorize(self, estimated_usd, experiment=False, confirmed=False):
        limit = self.settings.max_experiment_cost_usd if experiment else self.settings.max_run_cost_usd
        if estimated_usd > limit:
            raise BudgetExceeded(f"Estimated cost ${estimated_usd:.4f} exceeds configured limit ${limit:.2f}.")
        if self.spent_usd + estimated_usd > self.settings.total_project_budget_usd:
            raise BudgetExceeded("Execution would exceed TOTAL_PROJECT_BUDGET_USD.")
        if experiment and not confirmed:
            raise BudgetExceeded("Experiment cost requires explicit confirmation.")

    def record(self, cost_usd):
        self.spent_usd = round(self.spent_usd + float(cost_usd), 8)


def estimated_run_cost(settings=None, input_tokens=4000, output_tokens=None):
    """Conservative preflight estimate; this does not contact a provider."""
    settings = settings or Settings.from_env()
    output_tokens = output_tokens or settings.max_output_tokens
    return estimate_cost(input_tokens, output_tokens, settings.anthropic_model)


def create_anthropic_client(settings=None):
    """Create a live client only when the caller explicitly requests live mode."""
    settings = settings or Settings.from_env()
    if not os.getenv("ANTHROPIC_API_KEY"):
        raise ValueError("Live mode requires ANTHROPIC_API_KEY; no offline fallback is used.")
    try:
        from anthropic import Anthropic
    except ModuleNotFoundError as exc:
        raise RuntimeError("Live mode requires the 'anthropic' package. Install requirements.txt first.") from exc
    return Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
