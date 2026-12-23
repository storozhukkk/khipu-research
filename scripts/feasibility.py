"""Plan one fixed sign test on independent, non-tied family pairs, before scoring."""

import argparse
from dataclasses import dataclass

LIMIT = 1000


@dataclass(frozen=True)
class Estimate:
    critical_wins: int | None
    power: float
    first_adequate: int | None


def estimate(available, win_rate, alpha=0.05, power=0.80):
    if type(available) is not int or not 0 <= available <= LIMIT:
        raise ValueError(f"available must be an integer from 0 through {LIMIT}")
    if not (0.5 < win_rate <= 1 and 0 < alpha < 0.5 and alpha < power < 1):
        raise ValueError("require 0.5 < win rate <= 1, 0 < alpha < 0.5 and alpha < power < 1")

    # Tail k is the probability of at least k wins. Update in descending order
    # so each term uses both probabilities from the previous sample size.
    null, alternative = ([1.0] + [0.0] * (LIMIT + 1) for _ in range(2))
    critical, current, threshold = None, 0.0, 1
    for n in range(1, LIMIT + 1):
        for k in range(n, 0, -1):
            null[k] = (null[k] + null[k - 1]) / 2
            alternative[k] += win_rate * (alternative[k - 1] - alternative[k])
        while threshold <= n and null[threshold] > alpha:
            threshold += 1
        if n == available:
            critical = threshold if threshold <= n else None
            current = alternative[threshold]
        if n >= available and alternative[threshold] >= power:
            return Estimate(critical, current, n)
    return Estimate(critical, current, None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--available", type=int, required=True)
    parser.add_argument("--win-rate", type=float, required=True)
    parser.add_argument("--alpha", type=float, default=0.05)
    parser.add_argument("--power", type=float, default=0.80)
    args = parser.parse_args()
    try:
        result = estimate(args.available, args.win_rate, args.alpha, args.power)
    except ValueError as error:
        parser.error(str(error))
    print(f"One-sided sign test vs 50%, planned win rate {args.win_rate:.2%}, "
          f"alpha {args.alpha:g}, target power {args.power:.2%}")
    print(f"Available independent non-tied pairs {args.available}, "
          f"critical wins {result.critical_wins or 'unattainable'}, power {result.power:.2%}")
    if result.first_adequate is None:
        print(f"No adequate size through {LIMIT}. Additional pairs needed > {LIMIT - args.available}.")
    else:
        print(f"First adequate size from here {result.first_adequate}, "
              f"additional pairs needed {result.first_adequate - args.available}.")
    print("Recheck the final size before scoring. Exact power can fall at the next integer.")


if __name__ == "__main__":
    main()
