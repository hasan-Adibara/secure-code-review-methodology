# Secure code review methodology: refuse to read most of the code

You will never review 500,000 lines, and pretending otherwise produces shallow coverage everywhere and real findings nowhere. The honest premise of manual secure code review is that roughly two percent of a codebase carries ninety percent of the attacker-reachable risk: authentication and session handling, authorization decisions, file upload and download paths, deserialization, query and command construction, and the framework glue between them. The methodology's entire job is finding that two percent fast, proving findings against live behavior, and having the discipline to state what was not reviewed. Most review guidance leaves prioritization undefined, which is why most review deliverables read like grep output organized by file name. This is the method I run with my team, time-boxed by attacker value, and its noise discipline is simple: a review that spends attention on unreachable code is spending its loudest resource on its quietest return.

The mental model that keeps the time-boxing honest is reviewer spot rate: how many lines per hour a reviewer can genuinely evaluate, which for dense framework code is realistically 500-1,000 lines per hour of careful reading -- slower in auth logic, faster in boilerplate. Spot rate turns coverage from a feeling into arithmetic: 16 reviewer-hours at 800 lines/hour is about 13,000 lines, or 2.6% of a 500k codebase. Once you accept the number, every methodological choice becomes a routing decision about where those 13,000 lines go, and "we reviewed the codebase" becomes the dishonest sentence it always was. My whole method is one long argument about routing.

## Enter through the route map, not the directory tree

Entry points first, always: routing tables, controller and handler directories, API definition files (OpenAPI specs, GraphQL schemas), and middleware or filter chains. The route map is the review's table of contents -- every route is an attack-surface unit, and unauthenticated routes get reviewed before authenticated ones, because they are reachable by everyone including me. Next, configuration: secrets in config files, debug flags, dependency manifests, and framework security settings -- CSRF protection, cookie flags, serializer permissions, CORS definitions. Reading config early calibrates everything after, because a framework running with protections disabled changes which idioms are dangerous. I also pull the git log briefly: recent feature branches show where the team is least practiced, and fresh code is where fresh bugs live. A review that starts at `models/` and works alphabetically has already lost the argument about what matters.

## Sink hunting with source discipline

Grep-driven traversal from user input to dangerous sink is the workhorse, but it works only with a per-language sink list built before starting. The sink lists differ more than people expect: in PHP the ORDER BY clause is the classic unparameterizable gap; in Java the deserialization and expression-language sinks (SpEL, OGNL) dominate; in .NET it is `BinaryFormatter` and `TypeNameHandling`; in Node it is prototype-pollution merging into `child_process`. The discipline that separates this from scanner output is tracking the source: for each candidate finding, trace whether attacker-controlled data actually reaches the sink without validation, and note the exact path. A sink without a reachable source is trivia. Every engagement should leave the sink list wiser: a sink list that never learns is a checklist pretending to be experience. Prioritizing by reachability, not by dangerousness-in-the-abstract, is what makes review time convert into exploit-proof findings instead of style complaints. My grep pass is deliberately boring and scripted:

```
    grep -rnE "(\$_GET|\$_POST|\$_REQUEST|request\.(query|params|body)|@RequestParam)" app/ \
      | cut -d: -f1 | sort | uniq -c | sort -rn | head -20
```

That frequency list is not a findings list -- it is a map of where attacker-controlled data lives, which tells me which files the source-to-sink tracing should start from. The counts direct attention; only the trace proves anything.

## The decision points

Fork one: grep first or read the route map first. The tempting option is grep, because it produces output instantly and feels like progress. Wrong turn -- grep before the route map produces sink candidates in code no attacker can reach, and you spend the trace budget proving reachability for sinks a router constraint already blocks. Route map first calibrates which directories even matter; grep then only runs against reachable code. The order changes the hit rate of every subsequent hour.

Fork two, on a promising sink with a plausible path: trace exhaustively or verify live early. The tempting option is the complete static trace -- follow the data through every helper until proven. Wrong economics: one hour of static tracing on a tangled path often resolves to "maybe," while thirty minutes against a running instance resolves to fact. The right sequence is trace until plausible, then verify live, then finish the trace only if verification succeeds. My own early-career story at the bottom of this page is the receipt for this ordering.

Fork three, mid-review with budget remaining: widen coverage or deepen the found seam. The tempting option is widening -- one more directory, one more flow, the comfort of more green on the coverage map. Wrong more often than not: a seam that produced one finding (an IDOR on invoice IDs, say) usually produces siblings, because the missing authorization pattern is a decision, not an accident. Two more hours on the seam's neighborhood typically yields three more findings; two more hours on a fresh directory yields surface impressions. Depth-first on proven seams until the pattern exhausts, then widen.

## Authorization is where grep fails

Injection sinks are greppable; authorization logic is not, because it is defined by absence -- the query that forgets the tenant filter, the object fetch that never checks ownership. This is why authorization review is a designed exercise, not a search: pick the object-handling endpoints, and for each, ask what distinguishes an authorized request from an unauthorized one, and where in the code that distinction is enforced. IDOR-class findings come from exactly this pass, and they are the highest-severity class I find in modern applications because they bypass every perimeter control with a valid session. Multi-tenant systems deserve a dedicated pass on every query path that takes an ID: does the ORM scoping apply, or is there a raw fetch beside it? The insight: authorization bugs live at the seams between framework conveniences and hand-written queries, because developers assume the framework's scoping follows the data everywhere. It follows the data only where it is written.

## Prove findings against live behavior

Every candidate finding gets verified against a running instance before it enters the report -- static conviction is not evidence. This catches the majority of false positives: the sink that is unreachable because a router constraint blocks it, the "dangerous" config that a middleware neutralizes, the deserialization call behind an internal-only endpoint. The verification pass also upgrades findings: proving a file read becomes proving config-file disclosure becomes proving credential access, and severity follows the demonstrated chain. I budget roughly a third of review time for verification, and I consider reviews that skip it to be unverified hypotheses dressed as findings. The discipline also protects the client relationship: nothing erodes trust faster than a report whose first three findings do not reproduce.

## Time-boxing honestly

Reviews run in fixed windows, so honesty about coverage is part of the deliverable. My structure: a fixed allocation to the entry-point map and config pass, the largest block to the attacker-reachable two percent, a fixed block to verification, and an explicit statement of what was not reviewed -- which directories, which flows, which languages. "Not reviewed" is not a weakness in the report; it is the difference between a review and an implication. The payoff: an organization that receives an honest coverage statement learns where its residual risk actually sits, which is more valuable than an inflated findings list covering the same familiar ground. Teams that accept vague review coverage are buying the feeling of assurance, and feelings do not patch anything. I also ship the review plan itself with the report -- which files, in what order, why -- so the client can audit the coverage decision instead of trusting it.

The spot-rate arithmetic makes the coverage statement concrete: at 800 careful lines per hour, a 40-hour engagement reads ~32,000 lines across tracing and verification, and the report should say which 32,000 -- and which 468,000 it did not. A client who hears "6% coverage, chosen by attacker reachability, fully verified" can make decisions; a client who hears "we reviewed the application" cannot.

## Framework knowledge is force multiplication

Most of the two percent is framework-shaped: Spring's SpEL and actuator surface, Django's raw-query escapes, Rails' eval-adjacent helpers, Laravel's `whereRaw`. Reviewers who know the framework's escape hatches find in minutes what generic reviewers miss in days. Budget learning time accordingly -- one deep framework reference per engagement beats five shallow checklists. The sink list itself should be a living repo artifact, and for Java it starts roughly here:

```
    grep -rnE "(Runtime\.getRuntime|ProcessBuilder|ScriptEngine|\
    SpelExpressionParser|parseExpression|ObjectInputStream|readObject\()" \
    src/ --include="*.java"
```

## Failure modes of the review itself

The method fails in recognizable ways, and each has a tell. The grep-overfit: sink counts dominate attention and the review produces ten injection findings and zero authorization findings -- the tell is a report with no IDOR-class item in a multi-tenant app, which is statistically implausible; the recovery is a forced authorization pass on the object endpoints before writing anything. The framework illusion: findings phrased against the framework's safe API ("Laravel's query builder allows injection") that dissolve because the developer used a parameterized variant -- the tell is any finding sentence naming a framework feature rather than a line of code; the recovery is rereading the actual call with the framework docs open. Verification theater: the reviewer "verifies" against a staging instance with seeded data, where user A and user B are the same account -- the tell is verification screenshots that never show two distinct identities. And the coverage lie by omission: the report says nothing about what was skipped, which reads as completeness -- the tell is a coverage section with no directory names. The wrong recovery in every case is defending the report; the right one is the spot-rate statement, because a bounded claim survives scrutiny and an unbounded one never does.

## What the method leaves observable, and a note from the field

Code review is a pre-deployment control, so its "detection section" is really about making review claims testable and keeping the deployed code honest afterward. The artifacts worth instrumenting:

| Review claim | Verification artifact | Residual-runtime telemetry |
|---|---|---|
| Injection sink unreachable | router-constraint citation + live 403/404 proof | WAF/audit log for the parameter pattern |
| Authorization enforced at layer X | request-diff PoC (user A ID in user B session) | per-object authz failure logs, 403 rates by route |
| Deserialization restricted | allowlist config citation + rejected-payload PoC | exceptions on deserializer paths (TypeException-class logs) |
| Upload chain complete | blocked-extension PoC + storage location citation | upload endpoint anomaly metrics, AV scan events |

One report early in my career shaped the verification rule: I reported a `Runtime.exec` sink built from request parameters as a critical, on static evidence alone. The build server rejected the finding -- and they were right, because a servlet filter four layers up stripped every character the payload needed, in code I had never opened. The sink existed; the path did not. That embarrassment is why a third of my review budget is now live verification, and why my reports cite the exact source-to-sink path with line numbers for every claim. A finding without a traceable path is an opinion, and clients are right to reject opinions. The same discipline works in reverse: when a client disputes a finding, the trace decides the argument in minutes, and disputes that would have become escalations end as corrections to my own model of the framework.

## Closing

Manual code review is an exercise in refusing to read most of the code. The craft is choosing which two percent, proving what you claim, and saying plainly what you never opened.

## What the other side would say: the strongest alternative is SAST-plus-LLM automation -- and its blind spots are architectural

Automation has earned its place: it greps every file, never tires of the tenth injection pattern, and prices near zero per line. What it cannot do is reason about architecture -- that the "admin-only" endpoint is reachable because a router misconfiguration exposes it, that the object ID in the friendly endpoint is the same one the internal service trusts, that two individually-fine components compose into a vulnerability. Every automated false-positive economy (trivial to generate, expensive to dismiss) is the mirror of what it misses: true positives that require knowing what the system is for. So the review method in this file is organized around exactly the layers automation lacks -- route maps, authorization seams, cross-component data flows -- with the mechanical layers delegated. Can the division hold as LLMs improve? The architectural reasoning is improving too, but its verification problem is not: an automated reviewer's plausible-sounding architectural claim is harder to verify than its regex match, and unverifiable findings cost review time. The dialectic's resolution: automation proposes, the human verifies against live behavior (the earlier "prove findings" section), and the pairing is judged by throughput of verified findings, not by volume of output from either side.

## One run, start to finish: one IDOR finding from route map to verified report artifact

Follow the finding through the full method. (1) Route map -- the review starts by enumerating routes from the framework's router tables, not by walking directories; the map shows two controllers touching the same object model, one behind an admin guard, one not. (2) Sink/source pass -- the non-admin controller passes a client-supplied object ID straight into the data layer's find-by-id; automation would flag "user input to query," which is true and unactionable. (3) Authorization seam -- the question is whether the data layer scopes queries by tenant; the ORM's global-scope config says yes for the admin controller's code path, and says nothing for this one. (4) Live verification -- with the staging environment authorized, two test principals are created and principal A requests principal B's object by ID; the response returns B's data. (5) Impact bound -- the same request with A's tenant header modified returns 403, so the leak is scoped to the un-scoped code path, not a global hole; the report states the boundary precisely. (6) Artifact -- the request pair, the router excerpt, and the ORM config diff are packaged; the finding cites the route, not the line number, because line numbers rot and routes are the client's own vocabulary. (7) Fix verification -- the patch adds the scope to the data-layer call, and the review's re-test replays the pair; a 403 closes the loop. Seven steps, of which automation participates in two -- and the two it skips are the ones that turned a grep hit into a proven, bounded, client-actionable finding.

## Actor tiers on the same weakness

A mass scanner probes sequential object IDs across public endpoints and finds the un-scoped route within minutes of facing it; rate limits and randomness in IDs slow them by days, not by design. A targeted adversary maps the route table first (from a leaked JS bundle, mobile app, or API docs), identifies which controllers share object models, and tests only the seams -- their reconnaissance is the architectural reasoning the defenders' automation cannot do. A patient intrusion set finds the seam once, uses it quietly for months, and the detection signature is not the request pair but the access-pattern asymmetry this file's artifact tracks. The tier structure explains why the review's route-map-first ordering matters: it puts the seams at the top of the review queue, where the higher tiers go first.

## Detection artifact: authorization-failure asymmetry on object routes

```text
# detection_rule: cross-principal object access asymmetry
# intent: surface IDOR probing and quiet exploitation in prod telemetry
DATA:      app access logs: principal, object, tenant, action, result
WINDOW:    24h rolling, per principal
MODEL-A:   principal requesting objects outside its tenant norm (ratio vs
           30-day baseline) -> P3, enrich with object sensitivity class
MODEL-B:   same object requested by principals in >N distinct tenants
           within 1h -> P2 (mass probing or shared-resource logic bug)
MODEL-C:   403->200 transition for one principal+object pair after access
           grant change -> P4 audit (expected; confirm ticket exists)
SUPPRESS:  service accounts with documented cross-tenant jobs (CMDB-kept)
TUNE:      monthly; every suppression carries a reason and an owner
```

MODEL-B is the one most teams lack, and it is the signature of the quiet tier: a shared object lighting up across tenants is either a bug or a breach, and both deserve the page.

## What I would hunt next

Two threads. First: route-map extraction as a standing artifact -- if the review's route map were generated in CI and diffed per release, new unguarded routes would surface as code review items before deployment, which moves the whole method left of production. Second: automation-verification pairing metrics -- tracking which SAST/LLM findings survive live verification, by category, would produce an empirical trust table for the automation, replacing the current folklore about false-positive rates with per-shop numbers. Both need the route map to be machine-readable, which is a one-week tooling task with a permanent payoff.

## Proof of concept

v5-poc/secure-code-review-methodology-poc.py is the route-map-first method reduced to a planner: it reads the routes fixture, scans only the handlers the routes name, scores every (route, sink) pair by trust distance -- unauthenticated routes to dangerous operations rank highest -- and prints the reading order. The core:

```python
auth_rank = {"none": 3, "session": 1, "admin": 0}[auth]
weight = SINKS[kind][1] + auth_rank
```

Expected output: `[queue ]` lines ranking the unauthenticated `/api/admin/restore` handler (subprocess on a client-controlled path) above the session-authenticated export, `[skip ]` lines for routes with no reachable sinks -- `/healthz` and the parameterized search handler get read by nobody -- and a `[plan ]` line naming the two files to read before anything else. Five routes, three files, one verdict: most of the code never needs reading.

## The lab

v5-lab/secure-code-review-methodology-lab.yml runs the planner in a stock python container against v5-lab/secure-code-review-methodology-fixture/ (routes plus a three-file fixture app). The fixture encodes the method's claim: severity lives where unauthenticated request input meets a dangerous operation, and a reviewer who starts at the directory tree instead of the route map reads in exactly the wrong order.

---

**Hasan Adibara** -- Pentest Team Lead (MTN Irancell), Red Team Operations, Web & Network Penetration Testing. PTES / OWASP / MITRE ATT&CK.

## What breaks eventually

### The scale wall
Sink-driven review finds the classic bugs; the senior surface is *review triage under volume* — you cannot read everything, so the senior reviewer ranks code by attacker value: authentication and session state first, then trust-boundary crossings, then anything that deserializes or executes, and the frameworks' own upgrade diffs last-but-never-skipped. At scale the methodology is an allocation strategy with a written rationale, not a checklist order.

### Past the playbook
Two disciplines past sinks: *data-flow tracing across boundaries* (the bug is at the confluence — user state written here, trusted there, rendered somewhere else; the senior reviewer follows the data, not the function), and *the churn lens* (recently changed code is the least-fuzzed code — prioritize the diff, and audit every security-relevant fix for the incomplete-fix variant, because the first patch is usually partial). The advanced output is calibrated: each review's findings include the areas consciously not reviewed and why, so the client knows the method's honest boundary.

### Related notes
Language depth is in the sibling repos (`secure-code-review-python`, `-php`, `-dotnet`); the churn method's documented proof is `variant-hunt-kit`; the framework-native review is `aspnet-security-review`.
