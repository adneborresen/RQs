"""Paired child-level engine.

Every simulated child is followed from birth to the 18th birthday in a world without the program and in
the same world with it: same family, same planned saving, same birth month, same market path. Children
born in the same month share returns because factor tables are indexed by calendar month.

All flows are real dollars (price base July 2026) at the start of an age-month. The outcome is linear in
flows, so a child's assets at 18 are a sum of terms ``coefficient x factor[birth_month, age_month]``:

    V_x[b, a]  value at 18 of $1 placed in asset x at age-month a by a child born in calendar month b
    C_x[b, a]  value at 18 of $1 a month placed in asset x in age-months 0 .. a-1
    N_ta[b, a] value at 18 of $1 *nominal* placed in the Trump Account at age-month a
    T_x[b, a]  value at 18 if everything saved in x before age-month a is moved to the Trump Account at a

Assets: ta (Trump Account), edu (529/Coverdell), dep (deposit accounts titled to the child).
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace

import numpy as np

AGES = 216  # months from birth to the 18th birthday
COHORTS = 48  # births January 2025 .. December 2028
CALENDAR = COHORTS + AGES
PROGRAM_START = 18  # July 2026, counted from January 2025: first month money can enter an account
ELECTIONS_OPEN = 12  # January 2026: Form 4547 can be filed with 2025 tax returns
QUINTILES = 5


# ---------------------------------------------------------------- market side

@dataclass(frozen=True)
class Assets:
    """How each account is invested. Fees are annual and enter here only."""
    fee_ta: float
    fee_edu: float
    edu_equity_birth: float  # equity share of education accounts at birth ...
    edu_equity_18: float  # ... and at 18, linear in between
    edu_equity_by_age: tuple[float, ...] | None = None  # or one share per year of age, 0 to 17

    def edu_equity(self, age_years: np.ndarray) -> np.ndarray:
        """Equity share of education accounts at the given ages; the rest is in bonds."""
        if self.edu_equity_by_age is not None:
            return np.asarray(self.edu_equity_by_age)[np.clip(age_years, 0, 17).astype(int)]
        return self.edu_equity_birth + (self.edu_equity_18 - self.edu_equity_birth) * age_years / 18


def factor_tables(paths: dict[str, np.ndarray], assets: Assets) -> dict[str, np.ndarray]:
    """Factor tables for a batch of market paths.

    paths: r_equity, r_bond, r_bill (real monthly returns) and price (price level at the start of the
    month relative to July 2026), each of shape (n_paths, CALENDAR).
    """
    cal = np.arange(COHORTS)[:, None] + np.arange(AGES)[None, :]
    eq, bd, bl = (paths[k][:, cal] for k in ("r_equity", "r_bond", "r_bill"))
    w = assets.edu_equity((np.arange(AGES) + 0.5) / 12)
    growth = {
        "ta": 1 + eq - assets.fee_ta / 12,
        "edu": 1 + w * eq + (1 - w) * bd - assets.fee_edu / 12,
        "dep": 1 + bl,
    }
    out = {}
    one = np.ones(eq.shape[:2] + (1,))
    for x, g in growth.items():
        v = np.concatenate([np.cumprod(g[..., ::-1], axis=-1)[..., ::-1], one], axis=-1)
        out[f"V_{x}"] = v
        out[f"C_{x}"] = np.concatenate([0 * one, np.cumsum(v[..., :-1], axis=-1)], axis=-1)
    price = paths["price"][:, cal]
    out["N_ta"] = np.concatenate([out["V_ta"][..., :-1] / price, one], axis=-1)
    for x in ("edu", "dep"):
        out[f"T_{x}"] = out[f"C_{x}"] * out["V_ta"] / out[f"V_{x}"]
    return out


# ---------------------------------------------------------------- children

@dataclass(frozen=True)
class Children:
    quintile: np.ndarray  # 0 (lowest fifth) .. 4 (highest fifth), fixed at birth
    birth: np.ndarray  # calendar month of birth, 0 .. COHORTS-1
    plan_edu: np.ndarray  # planned real saving per year in education accounts without the program
    plan_dep: np.ndarray  # same, deposit accounts titled to the child
    u_lag: np.ndarray  # uniform draw that decides when a recipient's parents elect

    def __len__(self) -> int:
        return len(self.quintile)

    @property
    def saver(self) -> np.ndarray:
        return (self.plan_edu + self.plan_dep) > 0

    @property
    def growth_end(self) -> np.ndarray:
        """Age in months on 1 January of the year the child turns 18, when program contributions stop."""
        return AGES - self.birth % 12


# ---------------------------------------------------------------- policy and behavior

def by_quintile(x) -> np.ndarray:
    return np.broadcast_to(np.asarray(x, float), (QUINTILES,)).copy()


@dataclass(frozen=True)
class Scenario:
    """Policy design plus behavior. Scalars apply to every fifth; lists run from lowest to highest fifth."""
    grant: np.ndarray | float = 1000.0  # nominal federal deposit per recipient
    automatic: bool = False  # pay every eligible child at the earliest date, whether or not parents act
    receipt: np.ndarray | float = 1.0  # share of children whose parents ever claim the account and elect the deposit
    prompt: np.ndarray | float = 1.0  # share of those who act promptly; the others act late
    prompt_delay_years: float = 0.0  # mean wait from birth (or January 2026) to the election, prompt group
    late_delay_years: np.ndarray | float = 0.0  # same, late group
    processing_months: int = 2  # election to deposit; also birth to deposit when payment is automatic
    saver_odds: float = 1.0  # odds of claiming for children with planned saving, relative to those without
    displacement: np.ndarray | float = 0.0  # cut in other child saving per $1 of federal deposit
    contrib_share: np.ndarray | float = 0.0  # share of all children whose family adds money that is new to the child
    contrib_amount: np.ndarray | float = 0.0  # real dollars a year per such child
    contrib_saver_odds: float = 1.0
    from_parents: np.ndarray | float = 0.0  # share of that money taken from the parents' own saving
    redirect: np.ndarray | float = 0.0  # share of the child's other planned saving that account holders pay in here instead
    parent_offset: np.ndarray | float = 0.0  # cut in the parents' own saving per $1 of federal deposit
    stock_transfer: np.ndarray | float = 0.0  # share of existing child assets moved in at claim
    employer_share: np.ndarray | float = 0.0  # share of all children with a one-off employer match
    employer_match: float = 0.0  # nominal, paid with the federal deposit
    donor_share: np.ndarray | float = 0.0  # share of the donor's birth years reached
    donor_gift: float = 0.0  # one-off nominal philanthropic deposit
    donor_births: tuple[int, int] = (0, COHORTS)  # birth months covered, end excluded
    donor_from: int = PROGRAM_START  # first calendar month of the gift
    donor_claim_by: int = CALENDAR  # last calendar month in which the account can be claimed for it
    contribution_limit: float = 5000.0  # real, family plus employer, per year
    employer_limit: float = 2500.0

    def but(self, **kw) -> "Scenario":
        return replace(self, **kw)


NO_PROGRAM = Scenario(receipt=0.0)


def split_by_saver(target: np.ndarray, saver: np.ndarray, quintile: np.ndarray, odds: float, cap: np.ndarray | None = None) -> np.ndarray:
    """Child-level probabilities that average to `target` in each fifth with the given saver odds ratio.

    With `cap` (a probability per child, the same for all savers and for all non-savers of a fifth) nobody
    exceeds it, and the other children make up the difference as far as their own cap allows.
    """
    if odds == 1 and cap is None:
        return np.asarray(target, float)[quintile]
    out = np.empty(len(quintile))
    for q in range(QUINTILES):
        m = quintile == q
        t, s = float(target[q]), float(saver[m].mean()) if m.any() else 0.0
        c1, c0 = (1.0, 1.0) if cap is None else (cap[m & saver].max(initial=0), cap[m & ~saver].max(initial=0))
        if t <= 0 or t >= s * c1 + (1 - s) * c0:
            out[m] = np.where(saver[m], c1, c0) if t > 0 else 0.0
            continue
        lo, hi = 0.0, 1.0  # solve s*p1(p0) + (1-s)*p0 = t for the non-saver probability p0
        for _ in range(50):
            p0 = (lo + hi) / 2
            p1 = min(odds * p0 / (1 - p0 + odds * p0), c1)
            lo, hi = (p0, hi) if s * p1 + (1 - s) * min(p0, c0) < t else (lo, p0)
        out[m] = np.where(saver[m], p1, min(p0, c0))
    return out


@dataclass
class Terms:
    """Flat list of (component, table, coefficient, age index) with one entry per child."""
    items: list = field(default_factory=list)

    def add(self, component: str, table: str, coef: np.ndarray, age: np.ndarray) -> None:
        self.items.append((component, table, np.asarray(coef, float), np.asarray(age, int)))

    def window(self, component: str, table: str, coef: np.ndarray, start: np.ndarray, end: np.ndarray) -> None:
        """Monthly flow `coef` between two ages; `end` may be fractional (last month partly used)."""
        whole = np.floor(end).astype(int)
        part = end - whole
        self.add(component, table, -coef, start)
        self.add(component, table, coef * (1 - part), whole)
        self.add(component, table, coef * part, np.minimum(whole + 1, AGES))


def earliest_age(ch: Children, sc: Scenario) -> np.ndarray:
    """Age in months at the first date the federal deposit could arrive."""
    return np.maximum(sc.processing_months, PROGRAM_START - ch.birth)


def claim_age(ch: Children, sc: Scenario) -> np.ndarray:
    """Age in months when a claimed and elected account is first funded.

    Claimants are a mix of prompt and late electors. Each group waits an exponential time that starts at
    birth or in January 2026, whichever is later. Money follows after processing, never before July 2026
    and never after the growth period.
    """
    share, u = by_quintile(sc.prompt)[ch.quintile], ch.u_lag
    early = u < share
    rank = np.where(early, u / np.maximum(share, 1e-12), (u - share) / np.maximum(1 - share, 1e-12))
    mean = np.where(early, sc.prompt_delay_years, by_quintile(sc.late_delay_years)[ch.quintile])
    wait = -np.log1p(-rank) * mean * 12
    start = np.where(ch.birth < ELECTIONS_OPEN, 0, 0.5)  # 1 January 2026 for earlier births, else mid-month, as in calibrate.paid_by
    elected = np.maximum(0, ELECTIONS_OPEN - ch.birth) + np.floor(wait + start).astype(int)
    return np.minimum(np.maximum(elected + sc.processing_months, PROGRAM_START - ch.birth), ch.growth_end - 1)


@dataclass
class Outcome:
    terms: Terms
    receives: np.ndarray  # probability of ever receiving the federal deposit
    contributes: np.ndarray
    deposit_age: np.ndarray  # federal deposit
    claim_age: np.ndarray  # first month family, employer, donor or moved money can arrive
    federal_nominal: np.ndarray  # expected nominal federal deposit per child
    ledger: dict[str, np.ndarray]  # expected undiscounted real flows, for accounting checks


def family_flows(ch: Children, sc: Scenario, draw: np.ndarray | None = None) -> tuple[np.ndarray, ...]:
    """Probabilities of holding an account and of contributing, and monthly amounts within the annual limit.

    Returns claims, contributors, new money of a contributor, and planned saving redirected by a contributor
    and by any other account holder. With a uniform `draw` per child the probabilities become 0 or 1.
    """
    q, limit = ch.quintile, sc.contribution_limit
    claims = split_by_saver(by_quintile(sc.receipt), ch.saver, q, sc.saver_odds)
    gives = split_by_saver(by_quintile(sc.contrib_share), ch.saver, q, sc.contrib_saver_odds, cap=claims)
    if draw is not None:
        claims, gives = (draw < claims).astype(float), (draw < gives).astype(float)
    amount = np.minimum(by_quintile(sc.contrib_amount)[q], limit)
    wish = by_quintile(sc.redirect)[q] * (ch.plan_edu + ch.plan_dep)
    return claims, gives, amount / 12, np.minimum(wish, limit - amount) / 12, np.minimum(wish, limit) / 12


def apply(ch: Children, sc: Scenario, price_at_deposit: np.ndarray | None = None, draw: np.ndarray | None = None) -> Outcome:
    """Expected change in each child's assets relative to the same child without the program.

    Receipt and contribution enter as probabilities, so group means carry no receipt-lottery noise. For
    distributions across children pass `draw`, a uniform number per child that settles who takes part.
    `price_at_deposit` (calendar month -> price level) turns the nominal grant into the real amount
    families respond to when they cut other saving.
    """
    q, n = ch.quintile, len(ch)
    grant, disp = by_quintile(sc.grant)[q], by_quintile(sc.displacement)[q]
    claims, s, monthly, moved_s, moved_o = family_flows(ch, sc, draw)
    moved = s * moved_s + (claims - s) * moved_o  # expected redirected saving per month
    employer = np.minimum(min(sc.employer_match, sc.employer_limit), sc.contribution_limit - 12 * monthly)
    e = np.minimum(by_quintile(sc.employer_share)[q], claims)
    d = claim_age(ch, sc)
    covered = (ch.birth >= sc.donor_births[0]) & (ch.birth < sc.donor_births[1]) & (ch.birth + d - sc.processing_months <= sc.donor_claim_by)
    donor = by_quintile(sc.donor_share)[q] * covered
    p, f = (np.ones(n), earliest_age(ch, sc)) if sc.automatic else (claims, d)
    end = ch.growth_end
    price = np.ones(CALENDAR) if price_at_deposit is None else price_at_deposit
    real_grant = grant / price[ch.birth + f]

    t = Terms()
    plan = {"edu": ch.plan_edu / 12, "dep": ch.plan_dep / 12}
    total = plan["edu"] + plan["dep"]
    share = {x: np.divide(plan[x], total, out=np.zeros(n), where=total > 0) for x in plan}

    t.add("federal", "N_ta", p * grant, f)
    t.add("donor", "N_ta", donor * sc.donor_gift, np.maximum(d, sc.donor_from - ch.birth))
    t.add("employer", "N_ta", e * employer, d)

    # Existing child balances moved in at the claim date count as a contribution, so the annual limit applies (to the
    # amount saved, not to its value: outcomes stay linear in flows; docs/METHODS.md gives the size of the difference).
    saved = total * d
    stock = by_quintile(sc.stock_transfer)[q]
    stock = np.minimum(stock, np.divide(sc.contribution_limit, saved, out=np.ones(n), where=saved > 0))

    t.window("family", "C_ta", s * monthly, d, end)
    t.window("moved_in", "C_ta", moved, d, end)
    for x in plan:
        t.window("moved_out", f"C_{x}", -moved * share[x], d, end)
        t.add("stock_out", f"C_{x}", -claims * stock * plan[x], d)
        t.add("stock_in", f"T_{x}", claims * stock * plan[x], d)

    # Outside the child's assets: what the parents' own saving loses, valued at the Trump Account's return
    # so that the family total shows new money only.
    own = by_quintile(sc.from_parents)[q]
    if (own > 1 + 1e-9).any():
        raise ValueError("more than the whole contribution is taken from the parents' own saving")
    t.window("parents", "C_ta", -s * own * monthly, d, end)
    t.add("parents", "N_ta", -p * by_quintile(sc.parent_offset)[q] * grant, f)

    # Displacement by the federal deposit: planned saving stops from the deposit date until the cut has
    # been made. It cannot exceed what the family still planned to save.
    cut = np.zeros(n)
    for prob, left in ((s, total - moved_s), (claims - s, total - moved_o), (p - claims, total)):
        want = disp * real_grant
        made = np.minimum(want, left * (AGES - f))
        months = np.divide(made, left, out=np.zeros(n), where=left > 0)
        for x in plan:
            t.window("displaced", f"C_{x}", -prob * left * share[x], f, f + months)
        cut += prob * made

    span = end - d
    ledger = {
        "federal_real": p * real_grant,
        "family_total": (s * monthly + moved) * span,
        "family_new": s * (1 - own) * monthly * span,
        "family_from_parents": s * own * monthly * span,
        "family_redirected": moved * span,
        "displaced": cut,
        "stock_moved": claims * stock * total * d,
    }
    return Outcome(t, p, s, f, d, p * grant, ledger)


def baseline_terms(ch: Children) -> Terms:
    t = Terms()
    full = np.full(len(ch), AGES)
    t.add("edu", "C_edu", ch.plan_edu / 12, full)
    t.add("dep", "C_dep", ch.plan_dep / 12, full)
    return t


# ---------------------------------------------------------------- evaluation

def child_values(ch: Children, terms: Terms, tables: dict[str, np.ndarray], path: int = 0) -> dict[str, np.ndarray]:
    """Value at 18 of every component for every child on one market path."""
    out: dict[str, np.ndarray] = {}
    for comp, table, coef, age in terms.items:
        out[comp] = out.get(comp, 0) + coef * tables[table][path, ch.birth, age]
    return out


def group_loadings(ch: Children, terms: Terms) -> dict[tuple[str, str], np.ndarray]:
    """Collapse children to mean coefficients per fifth, birth month and age: (5, COHORTS, AGES + 1)."""
    size = np.bincount(ch.quintile, minlength=QUINTILES)
    out: dict[tuple[str, str], np.ndarray] = {}
    for comp, table, coef, age in terms.items:
        flat = np.ravel_multi_index((ch.quintile, ch.birth, age), (QUINTILES, COHORTS, AGES + 1))
        m = np.bincount(flat, weights=coef, minlength=QUINTILES * COHORTS * (AGES + 1))
        m = m.reshape(QUINTILES, COHORTS, AGES + 1) / size[:, None, None]
        key = (comp, table)
        out[key] = out[key] + m if key in out else m
    return out


def group_means(loadings: dict[tuple[str, str], np.ndarray], tables: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    """Mean value at 18 per component: arrays of shape (n_paths, 5)."""
    out: dict[str, np.ndarray] = {}
    for (comp, table), m in loadings.items():
        v = np.tensordot(tables[table], m, axes=([1, 2], [1, 2]))
        out[comp] = out[comp] + v if comp in out else v
    return out


def mean_by_fifth(ch: Children, terms: Terms, tables: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    """Same as `group_means` of the loadings, but quicker when there is only one market path."""
    if len(tables["V_ta"]) > 1:
        return group_means(group_loadings(ch, terms), tables)
    size = np.bincount(ch.quintile, minlength=QUINTILES)
    return {k: (np.bincount(ch.quintile, weights=v, minlength=QUINTILES) / size)[None] for k, v in child_values(ch, terms, tables).items()}


TRUMP_ACCOUNT = ("federal", "donor", "family", "employer", "moved_in", "stock_in")
OUTSIDE_CHILD = ("parents",)


def total(components: dict[str, np.ndarray], names=None):
    """Sum of the named components; by default everything earmarked for the child."""
    return sum(v for k, v in components.items() if (k not in OUTSIDE_CHILD if names is None else k in names))


def family_total(components: dict[str, np.ndarray]):
    """Child assets plus the change in the parents' own saving."""
    return sum(components.values())
