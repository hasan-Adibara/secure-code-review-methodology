# Secure code review methodology: refuse to read most of the code

You will never review 500,000 lines, and pretending otherwise produces shallow coverage everywhere and real findings nowhere. The honest premise of manual secure code review is that roughly two percent of a codebase carries ninety percent of the attacker-reachable risk: authentication and session handling, authorization decisions, file upload and download paths, deserialization, query and command construction, and the framework glue between them. The methodology's entire job is finding that two percent fast, proving findings against live behavior, and having the discipline to state what was not reviewed. Most review guidance leaves prioritization undefined, which is why most review deliverables read like grep output organized by file name. This is the method I run with my team, time-boxed by attacker value.

## Enter through the route map, not the directory tree

Entry points first, always: routing tables, controller and handler directories, API definition files (OpenAPI specs, GraphQL schemas), and middleware or filter chains. The route map is the review's table of contents -- every route is an attack-surface unit, and unauthenticated routes get reviewed before authenticated ones, because they are reachable by everyone including me. Next, configuration: secrets in config files, debug flags, dependency manifests, and framework security settings -- CSRF protection, cookie flags, serializer permissions, CORS definitions. Reading config early calibrates everything after, because a framework running with protections disabled changes which idioms are dangerous. I also pull the git log briefly: recent feature branches show where the team is least practiced, and fresh code is where fresh bugs live. A review that starts at `models/` and works alphabetically has already lost the argument about what matters.

## Sink hunting with source discipline

Grep-driven traversal from user input to dangerous sink is the workhorse, but it works only with a per-language sink list built before starting. The sink lists differ more than people expect: in PHP the ORDER BY clause is the classic unparameterizable gap; in Java the deserialization and expression-language sinks (SpEL, OGNL) dominate; in .NET it is `BinaryFormatter` and `TypeNameHandling`; in Node it is prototype-pollution merging into `child_process`. The discipline that separates this from scanner output is tracking the source: for each candidate finding, trace whether attacker-controlled data actually reaches the sink without validation, and note the exact path. A sink without a reachable source is trivia. Every engagement should leave the sink list wiser: a sink list that never learns is a checklist pretending to be experience. The consequence: prioritization by reachability, not by dangerousness-in-the-abstract, is what makes review time convert into exploit-proof findings instead of style complaints. My grep pass is deliberately boring and scripted:

```
    grep -rnE "(\$_GET|\$_POST|\$_REQUEST|request\.(query|params|body)|@RequestParam)" app/ \
      | cut -d: -f1 | sort | uniq -c | sort -rn | head -20
```

That frequency list is not a findings list -- it is a map of where attacker-controlled data lives, which tells me which files the source-to-sink tracing should start from. The counts direct attention; only the trace proves anything.

## Authorization is where grep fails

Injection sinks are greppable; authorization logic is not, because it is defined by absence -- the query that forgets the tenant filter, the object fetch that never checks ownership. This is why authorization review is a designed exercise, not a search: pick the object-handling endpoints, and for each, ask what distinguishes an authorized request from an unauthorized one, and where in the code that distinction is enforced. IDOR-class findings come from exactly this pass, and they are the highest-severity class I find in modern applications because they bypass every perimeter control with a valid session. Multi-tenant systems deserve a dedicated pass on every query path that takes an ID: does the ORM scoping apply, or is there a raw fetch beside it? The insight: authorization bugs live at the seams between framework conveniences and hand-written queries, because developers assume the framework's scoping follows the data everywhere. It follows the data only where it is written.

## Prove findings against live behavior

Every candidate finding gets verified against a running instance before it enters the report -- static conviction is not evidence. This catches the majority of false positives: the sink that is unreachable because a router constraint blocks it, the "dangerous" config that a middleware neutralizes, the deserialization call behind an internal-only endpoint. The verification pass also upgrades findings: proving a file read becomes proving config-file disclosure becomes proving credential access, and severity follows the demonstrated chain, not the primitive. I budget roughly a third of review time for verification, and I consider reviews that skip it to be unverified hypotheses dressed as findings. The discipline also protects the client relationship: nothing erodes trust faster than a report whose first three findings do not reproduce.

## Time-boxing honestly

Reviews run in fixed windows, so honesty about coverage is part of the deliverable. My structure: a fixed allocation to the entry-point map and config pass, the largest block to the attacker-reachable two percent, a fixed block to verification, and an explicit statement of what was not reviewed -- which directories, which flows, which languages. "Not reviewed" is not a weakness in the report; it is the difference between a review and an implication. The payoff: an organization that receives an honest coverage statement learns where its residual risk actually sits, which is more valuable than an inflated findings list covering the same familiar ground. Teams that accept vague review coverage are buying the feeling of assurance, and feelings do not patch anything. I also ship the review plan itself with the report -- which files, in what order, why -- so the client can audit the coverage decision instead of trusting it.

## Framework knowledge is force multiplication

Most of the two percent is framework-shaped: Spring's SpEL and actuator surface, Django's raw-query escapes, Rails' eval-adjacent helpers, Laravel's `whereRaw`. Reviewers who know the framework's escape hatches find in minutes what generic reviewers miss in days. Budget learning time accordingly -- one deep framework reference per engagement beats five shallow checklists. The sink list itself should be a living repo artifact, and for Java it starts roughly here:

```
    grep -rnE "(Runtime\.getRuntime|ProcessBuilder|ScriptEngine|\
    SpelExpressionParser|parseExpression|ObjectInputStream|readObject\()" \
    src/ --include="*.java"
```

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

---

**Hasan Adibara** -- Pentest Team Lead (MTN Irancell), Red Team Operations, Web & Network Penetration Testing. PTES / OWASP / MITRE ATT&CK.
