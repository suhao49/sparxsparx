# Medieval Society Simulation: Plan

Revision 2: incorporates an independent design review (see §12).

## 1. Core idea

A medieval village simulation in which **code holds the authoritative world
state** and language models only **choose actions** (from a closed, pre-filtered
set) and **narrate** outcomes that code has already resolved.

### 1.1 Setting

**Default: a single English manor, c. 1340–1400**, with the Black Death
(1348–49) as a scripted exogenous shock. All parameters, institutions, and
grievances are anchored to this setting.

The setting must be fixed before tuning: pre-1348 England (land scarce,
labour cheap) and post-1349 England (labour scarce, seigneurial reaction)
imply opposite parameter regimes. A continental setting would change the
repression model (e.g. the 1358 Jacquerie was suppressed by noble armed force,
unlike the largely judicial repression after 1381). Alternative: pre-plague
1300–1348 only.

### 1.2 Invariants

1. The model never writes numbers into the state. All magnitudes (amounts,
   success, damage, report figures) are computed by code.
2. Every state change, **including every validated model decision**, is an
   event in an append-only log. Replay reads decisions from the log and makes
   no model calls.
3. No LLM-written text enters any prompt. Memory and summaries shown to models
   are generated from structured events by templates.
4. Every action available to an LLM agent also has a heuristic code policy.
   LLMs replace the policy only for selected actors.

---

## 2. Architecture

### 2.1 World state (code-owned)

- **Household** is the economic unit:
  - holding size: virgate / half-virgate / cottar / landless;
  - tenure: free / villein;
  - stores: grain, livestock, coin; debts;
  - obligations: rent, labour services, tithe, mill suit, heriot, merchet,
    tallage, entry fines, court fines;
  - unrest, typed grievances, revolt threshold.
- **Person** is the social/narrative unit: name, age, sex, role/occupation,
  household, alive/dead, traits.
- **Relationship** edges: `(a, b, type, strength, cause_event_id, decay)`.
- **Village**: fields, demesne, mill, church, buildings, weather, calendar.
- **Market**: grain price and wage rate, computed by code from harvest and
  labour supply. The Statute of Labourers (1351) acts as a wage cap and a
  source of grievance.
- **Storage: SQLite.** Tables for the event log, per-turn state snapshots and
  the decision log.

### 2.2 Rules engine (code-owned)

Births, deaths, harvests, prices, wages, payments, unrest dynamics, knowledge
propagation and revolt checks are driven by rules and dice.

**Randomness.** RNG streams are derived from `(seed, turn, actor, purpose)`.
A retried or failed model call therefore cannot shift any later draw.

**Parameter anchors**, to be tuned in Phase 1:
- Grain yield ratio of roughly 3–5 harvested per seed sown, with wheat often
  around 4. Seed for the next crop is held back before consumption.
- Crude birth and death rates of about 30–40 per 1,000 per year, with high
  infant and child mortality. At ~150 people that is ~4.5–6 births a year,
  and small-number variance is expected.

### 2.3 Time

- **Code ticks monthly, always.** All rates are defined per month.
- **LLM decision cadence** is seasonal by default, matching the farming
  calendar and the quarter-day payments.
- During a crisis (rising, epidemic, war) the cadence switches to monthly,
  then reverts.

### 2.4 Closed action schema

v1 action enum:

```
WORK, BORROW, LEND, GIFT, PETITION, REFUSE_SERVICE, WITHHOLD_RENT,
POACH, STEAL, FLEE, RECRUIT, JOIN_RISING, NO_ACTION
```

Lord / bailiff actions (§3.3):

```
SET_RENT, SET_SERVICES, RULE_CASE, FINE, CONCEDE, APPEAL_TO_CROWN, NO_ACTION
```

Reeve actions:

```
REPORT_ACCURATE, REPORT_UNDERSTATE, REPORT_OVERSTATE
```

Example decision:

```json
{"actor": 42, "action": "STEAL", "target_household": 7, "item": "grain", "intent": "feed family"}
```

Rules:
- **Legal actions only.** Code precomputes each agent's legal
  `(action, target)` pairs from preconditions: location, capability,
  resources, relationship, rate limit. The tool call is constrained to that
  set, so schema rejections should be near zero.
- **Model chooses, code resolves.** The model picks the action and target.
  Code resolves success, magnitude and who knows about it.
- **Free text is flavour.** Fields such as `intent` never alter state.
- **Failure fallback.** A malformed or failed call falls back to the code
  policy's choice, which is logged as such.
- **Simultaneous resolution.** All decisions in a turn read the start-of-turn
  state and are resolved together. Conflicts (two actors claiming the same
  grain or the same target) are settled in a deterministic order derived from
  the turn seed.

### 2.5 Two model roles

| Role | Calls | Input | Output |
|------|-------|-------|--------|
| **Decision** | One per selected agent per decision turn | That character's knowledge set (§2.6) + templated memory + legal actions | One action from the legal set |
| **Narration** | One per decision turn | The resolved event log for the period | Prose only, never fed back |

Narration runs after resolution, so it can be **checked against** the state
automatically (§10). Models still hallucinate, so contradictions remain
possible and are measured.

### 2.6 Knowledge model

- Each event carries a **set of knowers**: participants and witnesses,
  determined by code.
- Knowledge spreads each tick along relationship edges with
  type-dependent probabilities. Tavern, church and market act as gossip
  hubs.
- The court roll is public, and the lord knows it.
- **The reeve's report** to the lord is a structured action
  (accurate / understate / overstate). Code generates its figures from the
  true state plus the chosen bias and noise.
- An agent's prompt contains only events in its knowledge set.

### 2.7 Memory

- **Per-character log**: a few templated lines drawn from that character's
  knowledge set.
- **Village history summary**: templated from the event log at fixed
  intervals (counts, notable deaths, harvests, disputes). It is not written
  by an LLM.

### 2.8 Reproducibility

- **Deterministic replay** from seed + event log + decision log, with no
  model calls.
- **Response cache** keyed by `(model, prompt, parameters)`. It is only a
  cost optimisation during development and is not used for replay.
- **Determinism test**: the same seed and the same decision log must produce
  a byte-identical event log.

---

## 3. Agent tiers

| Tier | Who | Size | Decision source |
|------|-----|------|-----------------|
| Background | All households not selected | 100–300 people per village | Code policy |
| Active | Selected villagers | 5–8 initially, up to ~15 | Cheap model |
| Fixed slots | Lord (or bailiff), reeve | 2 | Cheap model |
| Power (later) | Baron, king | Few | Scripted events first; model only if shown to add value |

- Armed force is rare at manor level. Many lords were absent, and a bailiff
  or steward ran the manor. Repression is mostly external and judicial (§4.6).
- Other villages are represented as summary numbers (population, food,
  unrest) until zoomed in.

### 3.1 Code policies

Every action has a heuristic policy based on stores, unrest, grievance,
traits and relationships. This policy:

1. drives all background households, so outcomes do not depend on who was
   selected;
2. is the fallback for failed calls;
3. is the **baseline** that LLM agents must beat in Phase 3 and 4 evaluations.

### 3.2 Active-agent selection

A code-computed salience score selects the top N each decision turn:

- involvement in a pending or unresolved event;
- unrest or grievance above threshold;
- recent major change (bereavement, land loss, court case);
- seasonally relevant role;
- a small random term and a cooldown.

Salience scores are logged every turn so that selection bias can be audited.

### 3.3 Lord / bailiff

- **Information asymmetry.** The lord never sees true unrest. He sees the
  reeve's report, the court roll and petitions. This is the main
  justification for spending model calls on him.
- **Decision space**: rent and service levels, court rulings and fines,
  concessions, and appeal to the Crown or sheriff for force.
  Marriage-making is out of scope; merchet is a fee.
- **Timing.** The lord decides on the **previous period's** report. New
  rates take effect from the next quarter day.

---

## 4. Peasant resistance and revolts

### 4.1 State variables per household

- **Unrest.** Short-run readiness to mobilise. Decays toward a baseline.
  Feeds the cascade.
- **Grievance.** A typed, targeted stock:
  `(target: lord | reeve | church | crown, cause_event_id, weight)`.
  - It decays slowly.
  - A concession resolves the grievances whose cause it addresses.
  - It lowers the household's revolt threshold and does not add to unrest
    directly, so the two are not double-counted.
- **Expectations / legitimacy** (optional; the interpretation is uncertain).
  A term for the gap between expected conditions and actual ones. The
  post-plague "thwarted expectations" reading is mainstream but debated.

### 4.2 Drivers

- **Raise unrest**: high rents or services, hunger, wage caps, harsh or
  arbitrary fines, land seizures, mill abuse, news of nearby risings.
- **Lower unrest**: good harvests, fair rulings, festivals, concessions.

### 4.3 Escalation ladder

Most resistance never becomes a rising. These outcomes are first-class
actions and outcomes, roughly in order of frequency:

1. Flight, poaching, theft.
2. Petition and litigation, for example the 1377 "Great Rumour" appeals to
   Domesday Book to claim ancient-demesne status.
3. Collective refusal of labour services; rent strikes.
4. Rising.

### 4.4 Trigger: threshold cascade

- A Granovetter-style cascade over the relationship graph.
- Each household has a threshold, derived from its grievance, traits and
  holding.
- Leaders (high grievance and high centrality; often better-off villagers)
  act as seeds.
- A household joins when the weighted share of its neighbours who have
  joined exceeds its threshold.
- Historical note: leadership by comparatively prosperous peasants and
  artisans fits the consensus on 1381, but it should not be generalised to
  all revolts.

### 4.5 Response window

The pipeline (§6) places the lord's decision before the cascade check. When
the lord's perceived signals rise, he may pre-empt with a concession, a fine
or exemplary punishment, or an appeal to the Crown.

### 4.6 Outcomes

Resolved by code from:
- cascade size and leadership;
- the clergy's stance, which can cut either way: some clergy led rebels
  (John Ball), while monastic landlords such as St Albans and Bury were prime
  targets;
- external force available (sheriff, royal commission);
- prior grievance.

Possible outcomes:

- **Records destroyed.** Court rolls and rentals are burned, and obligation
  and debt records are lost. This is followed by a delayed reprisal roll.
- **Judicial repression.** A royal commission hands out fines, hangings
  and forfeitures. Unrest falls, and grievance rises sharply.
- **Negotiated concession.** Rent or services are cut, and the matching
  grievances are resolved.
- **Durable new order: excluded** for this setting. It essentially never
  happened at manor level.

---

## 5. Institutions (only those feeding the resistance model)

- **Manorial court**: rulings and fines; the court roll is public knowledge
  and can be destroyed.
- **Reeve**: elected villein and the information channel to the lord; a
  fixed-slot agent.
- **Lord's mill**: compulsory use and fees; a recurring grievance.
- **Church / priest**: tithe, festivals, and an ambiguous stance in risings.
- **Crown**: scripted demands (taxes such as the poll taxes of 1377–81,
  labour legislation) and a source of external force.

---

## 6. Turn pipeline

**Monthly code tick:**

1. Advance the calendar. Apply seasonal rules (sowing, harvest) and payments
   due on quarter days.
2. Roll exogenous events: weather, disease, Crown demands.
3. Update the market (price, wage).
4. Propagate knowledge.
5. Run the code policies for background households.

**On decision turns** (seasonal; monthly in crisis), after step 5:

6. The reeve reports, based on the previous period.
7. The lord / bailiff decides on that report. The response window falls
   here.
8. Compute salience and select active agents. Build their legal action sets.
9. Decision calls run in parallel. On failure, fall back to the code policy.
10. Resolve all decisions simultaneously.

**Every tick:**

11. Update unrest and grievance. Check the cascade. Resolve any outcome.
12. Commit events and decisions to the log. Snapshot the state.
13. Narration call (decision turns only).

---

## 7. Cost and access

### 7.1 Per-run estimate

> calls ≈ (active agents + 2 fixed slots + 1 narration) × decision turns

| Run | Calculation | Calls | Tokens (~3.5k/call) |
|-----|-------------|-------|----------------------|
| Pilot, 5 years, seasonal | 18 × 20 | ~360 | ~1.3M |
| Evaluation, 20 seeds × 50 years | 18 × 200 × 20 | ~72,000 | ~250M |

These figures exclude retries, crisis-mode extra turns and development
iteration. **Cost is a constraint once evaluation runs are counted.**

### 7.2 Mitigations

- **Budget per experiment.** Each run has its own call and token budget.
- **Use code policies for Monte Carlo runs.** Reserve LLM agents for
  showcase runs and A/B comparisons.
- **Prompt caching** for the static prefix (rules, schema, setting).
- **Batch** the independent decision calls within a turn.

### 7.3 Access

Consumer subscription plans are generally not intended for programmatic,
many-calls-per-turn loops, and their limits and terms change. Verify current
terms. The per-token API is the expected route.

---

## 8. Phases and exit criteria

Order change: the lord agent comes **before** the peasant agents. The lord is
the plan's main justification for using a model, and one agent is cheaper to
evaluate than many.

### Phase 1: Rules engine and code policies (no LLM)

Exit criteria:
- **Life expectancy at birth** of 25–35 years.
- **Population trend** within ±1%/yr outside shocks.
- **Village extinction** in fewer than 1% of runs.
- **Determinism test** passes.
- **Monotonic sensitivity.** Doubling rent raises mean unrest and the
  frequency of resistance.
- **Rare risings at baseline.** Fewer than 1 per 50 years at baseline, and
  more frequent under stress scenarios such as a poll tax with a wage cap.

### Phase 2: Narrator

Exit criteria:
- **Automated checks** over 200+ turns match named entities, dead persons
  and items against the log.
- **Contradiction rate below a set target**, plus a sample read by hand.

### Phase 3: Lord + reeve agents

Covers the knowledge model, the reeve's report actions and the full
resistance ladder.

Exit criteria:
- The behaviour of an LLM lord with noisy information differs measurably
  from that of an LLM lord with perfect information.
- It also differs measurably from the code-policy lord, in concession
  timing, rent trajectory and rising frequency.

### Phase 4: Active peasant agents

Covers legal-action sets, salience selection and templated memory.

Exit criteria:
- **Action entropy** is reported.
- **Trait and action consistency**, rated blind.
- **Comparison against the code-policy baseline.** If the LLM agents are
  indistinguishable from the heuristic, stop or rethink.

### Phase 5: Scale

Baron, summarised neighbouring villages, and the king as an agent if it is
justified. Exit criteria to be defined after Phase 4.

---

## 9. Deferred / removed from initial scope

| Item | Decision |
|------|----------|
| Baron as LLM agent | Phase 5 |
| King as agent | Scripted Crown events |
| Multiple villages | After one village is stable over 50+ years |
| Expensive-model tier | Only after an A/B test against the cheap model |
| Marriage-making | Out of scope; merchet as a fee |
| "New order forms" outcome | Removed for the English setting |
| Active peasant agents >8 | After Phase 4 metrics pass |

## 10. Evaluation

- **Simulation sanity**: the numeric bands in Phase 1, measured over Monte
  Carlo runs with code policies.
- **Consistency**: an automated narration checker run against the event log.
- **Agent value**: LLM vs code policy, and noisy vs perfect information.
  Uses agreed metrics and blind rating.
- **Semantic failures**: an intent or action that contradicts the agent's own
  traits or memory. This replaces schema rejection as the primary quality
  metric.
- **Cost**: calls and tokens per in-game year, per experiment.

## 11. Open questions

1. **Setting**: the default c. 1340–1400, or pre-plague only?
2. **Initial manor size**: holdings mix (virgaters, cottars, landless) for
   ~150 people.
3. **Model choice**: which cheap model; whether any expensive model is used.
4. **Narration audience**: a reader-facing chronicle or a debugging aid. This
   affects length and frequency.

## 12. Review log

Revision 2 adopted the independent review's suggestions on the following:

- the setting;
- replay from the decision log;
- separate RNG streams;
- the action enum and simultaneous resolution;
- legal-action pre-filtering;
- the knowledge model;
- templated summaries;
- code policies for all actions;
- the monthly code tick;
- the pipeline order;
- typed grievance;
- the Granovetter cascade;
- historical corrections to outcomes and repression;
- the economy additions (holdings, price, wage, obligations);
- SQLite;
- the numeric exit criteria;
- the cost re-estimate;
- the lord-before-peasants phase order.

One qualification was added beyond the review: the judicial-repression model
is specific to the English setting. Continental cases such as the 1358
Jacquerie involved direct noble military suppression.
