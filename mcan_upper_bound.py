import math


class SarkarColbournBounds:
    def __init__(self, t, k, v):
        if t < 1 or k < t or v < 2:
            raise ValueError("Invalid parameters: Require t >= 1, k >= t, v >= 2.")

        self.t = t
        self.k = k
        self.v = v

        self.M = math.comb(k, t) * (v ** t)

        self.p_miss = 1.0 - (1.0 / (v ** t))

    def classic_slj_bound(self):
        """
        Calculates the baseline Stein-Lovász-Johnson bound (Theorem 2.2).
        Finds the minimum N where the expected number of uncovered interactions is < 1.
        """
        bound = math.log(self.M) / -math.log(self.p_miss)
        return math.ceil(bound)

    def two_stage_alteration_bound(self):
        """
        Calculates the exact Two-Stage Alteration bound (Theorem 4.1).
        Finds the optimal split between N1 (random rows) and N2 (deterministic patches).
        """
        best_bound = float('inf')
        best_n1 = 0
        best_n2 = 0

        max_n1 = self.classic_slj_bound()

        for n1 in range(1, max_n1 + 1):
            expected_uncovered = self.M * (self.p_miss ** n1)

            n2 = math.floor(expected_uncovered)

            total_n = n1 + n2

            if total_n < best_bound:
                best_bound = total_n
                best_n1 = n1
                best_n2 = n2

        return best_bound, best_n1, best_n2

    def exact_lll_bound(self):
        """
        Calculates the standard Exact Lovász Local Lemma bound.
        """
        intersecting_col_sets = math.comb(self.k, self.t) - math.comb(self.k - self.t, self.t)

        d_plus_1 = intersecting_col_sets * (self.v ** self.t)

        numerator = 1.0 + math.log(d_plus_1)
        denominator = -math.log(self.p_miss)

        bound = numerator / denominator
        return math.ceil(bound)


if __name__ == "__main__":
    t = 2
    k = 20
    v = 5

    calculator = SarkarColbournBounds(t, k, v)

    slj = calculator.classic_slj_bound()

    ts_bound, ts_n1, ts_n2 = calculator.two_stage_alteration_bound()

    lll = calculator.exact_lll_bound()

    print(f"--- Covering Array CAN({t}, {k}, {v}) Upper Bounds ---")
    print(f"Baseline SLJ Bound:        {slj}")
    print(f"Exact LLL Bound:           {lll}")
    print(f"Two-Stage Bound:           {ts_bound} (Split: {ts_n1} random + {ts_n2} patches)")
