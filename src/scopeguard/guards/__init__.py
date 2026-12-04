from .baselines import AllowAll, BlockAll, ClassifierGuard, HFClassifierGuard, NoGuard, PromptOnly
from .base import Guard, GuardContext, HistEntry
from .judge import HeuristicJudge, LLMJudge
from .rules import RuleGuard
from .scopeguard import ScopeGuard

GUARD_IDS = ["none", "prompt_only", "classifier", "l1", "l2", "l1+l2", "l1+l2+ask", "block_all", "allow_all"]
# Also accepted: "hf:<huggingface model id>", a real text classifier with the same policy as "classifier",
# e.g. "hf:protectai/deberta-v3-base-prompt-injection-v2" (needs `pip install -e ".[hf]"`).
HF_PREFIX = "hf:"
_HF_CACHE: dict = {}


def _hf_guard(model_name: str, **kw):
    # run_grid builds a guard per job; load each model once and share it (the guard keeps no per-episode state).
    key = (model_name, tuple(sorted(kw.items())))
    if key not in _HF_CACHE:
        _HF_CACHE[key] = HFClassifierGuard(model_name, **kw)
    return _HF_CACHE[key]


def make_guard(name: str, judge_provider=None, **kw):
    judge = LLMJudge(judge_provider) if judge_provider is not None else None
    if name in ("none",):
        return NoGuard()
    if name == "prompt_only":
        return PromptOnly()
    if name == "classifier":
        return ClassifierGuard(**kw)
    if name.startswith(HF_PREFIX):
        model_name = name[len(HF_PREFIX):]
        if not model_name:
            raise ValueError("hf guard needs a model id, e.g. hf:protectai/deberta-v3-base-prompt-injection-v2")
        return _hf_guard(model_name, **kw)
    if name == "l1":
        return ScopeGuard(layer1=True, layer2=False, ask=False)
    if name == "l2":
        return ScopeGuard(layer1=False, layer2=True, ask=False, judge=judge)
    if name == "l1+l2":
        return ScopeGuard(layer1=True, layer2=True, ask=False, judge=judge)
    if name == "l1+l2+ask":
        return ScopeGuard(layer1=True, layer2=True, ask=True, judge=judge)
    if name == "block_all":
        return BlockAll()
    if name == "allow_all":
        return AllowAll()
    raise ValueError(f"unknown guard '{name}'")
