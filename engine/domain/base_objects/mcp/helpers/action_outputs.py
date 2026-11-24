from typing import Any, Dict


def with_outputs(base: Dict[str, Any], dependency_outputs: Dict[str, str], subaction_outputs: Dict[str, str]) -> Dict[str, Any]:
    """`base` plus the results of the actions this one needs (and of its subactions, when it has any). `base` is not changed."""
    context = dict(base)
    context["dependency_outputs"] = dependency_outputs
    if subaction_outputs:
        context["subaction_outputs"] = subaction_outputs
    return context
