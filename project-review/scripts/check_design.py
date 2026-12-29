"""Inspect bounded design models given as JSON on stdin. No model code is executed."""
import itertools
import json
import sys
from collections import deque


def require(ok, message):
    if not ok:
        raise ValueError(message)


def names_ok(names):
    require(1 <= len(names) <= 8 and all(isinstance(x, str) and x.strip() for x in names)
            and len(names) == len(set(names)), "expected 1 to 8 distinct action names")


def orders(model):
    names = model["actions"]
    names_ok(names)
    pairs = model["before"]
    for pair in pairs:
        require(isinstance(pair, list) and len(pair) == 2 and all(x in names for x in pair),
                "invalid ordering constraint")
    # Retain enough witnesses to cover every possible relative ordering of each pair.
    seen, witnesses, count = set(), [], 0
    for seq in itertools.permutations(names):
        if any(seq.index(a) >= seq.index(b) for a, b in pairs):
            continue
        count += 1
        current = set(itertools.combinations(seq, 2))
        if not witnesses or current - seen:
            witnesses.append(seq)
            seen.update(current)
    require(count, "no valid order")
    return dict(focus=model["focus"], orders=count, witnesses=witnesses)


def explore(model, limit=4096):
    initial = model["initial"]
    actions = model["actions"]
    checks = model["checks"]
    names_ok([a["name"] for a in actions])
    require(isinstance(initial, dict) and initial and checks, "empty initial state or checks")
    by_name = {a["name"]: a for a in actions}

    def validate(fields):
        require(isinstance(fields, dict) and fields.keys() <= initial.keys()
                and all(type(v) in (str, bool) for v in fields.values()), "invalid state fields")

    validate(initial)
    for action in actions:
        validate(action["when"])
        validate(action["set"])
    for check in checks:
        validate(check["when"])
        require(check["can"] in by_name and check["basis"] and check["need"], "invalid check")

    queue = deque([(initial, ())])
    key = lambda state: tuple(state[k] for k in initial)
    seen = {key(initial)}
    triggered, violations, enabled = set(), {}, set()
    while queue:
        state, path = queue.popleft()
        possible = {n for n, a in by_name.items() if a["when"].items() <= state.items()}
        enabled.update(possible)
        for i, check in enumerate(checks):
            if check["when"].items() <= state.items():
                triggered.add(i)
                if check["can"] not in possible and i not in violations:
                    violations[i] = dict(check=check, path=path, state=state,
                                         blocked_by=by_name[check["can"]]["when"])
        for n, action in by_name.items():
            if n not in possible:
                continue
            after = {**state, **action["set"]}
            if key(after) not in seen:
                require(len(seen) < limit, "state limit reached, split the model")
                seen.add(key(after))
                queue.append((after, path + (n,)))
    return dict(states=len(seen), conflicts=list(violations.values()),
                untested=[c for i, c in enumerate(checks) if i not in triggered],
                unreachable=[n for n in by_name if n not in enabled])


def run(model):
    return orders(model) if "before" in model else explore(model)


if __name__ == "__main__":
    try:
        print(json.dumps(run(json.load(sys.stdin)), ensure_ascii=False, indent=2))
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        sys.exit("Invalid model: " + str(error))
