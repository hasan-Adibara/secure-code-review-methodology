# Secure Code Review Methodology

The manual secure code review method I run with my team during engagements: where to enter a codebase, how to time-box honestly, and how to spend effort on the lines an attacker can reach rather than the lines that are easy to grep. The discipline that separates useful review from security theater is prioritization, and that is what most guidance leaves undefined.

## The two percent problem

You will never review 500k lines, and pretending otherwise produces shallow coverage everywhere. What you can do is find the subset an attacker actually reaches: authentication and session handling, authorization decisions, file upload and download paths, deserialization, command and query construction, and the framework glue between them. In every codebase I have reviewed that is roughly two percent of the lines carrying ninety percent of the risk. The methodology's whole job is finding that two percent fast, proving findings against live behavior, and having the honesty to say what was not reviewed.

## Entering the codebase Entry

points first, always: routing tables, controller and handler directories, API definition files (OpenAPI specs, GraphQL schemas), and middleware or filter chains. The route map is the review's table of contents - every route is an attack surface unit, and unauthenticated routes get reviewed before authenticated ones. Next, the configuration: secrets in config files, debug flags, dependency manifests, and framework security settings (CSRF, cookie flags, serializer permissions). Reading config early calibrates everything after, because a framework running with protections disabled changes which idioms are dangerous. I also pull the git log briefly: recent feature branches show where the team is least practiced, and fresh code is where fresh bugs live.

## Sink hunting

Grep-driven traversal from user input to dangerous sink is the workhorse. Build a sink list per language before starting (exec-family, query constructors, template renderers, deserializers, file and path operations, redirect and URL builders), grep for each, then trace parameters backwards to request objects. The direction matters: input-to-sink tracing produces far fewer false positives than sink-to-input, because you confirm controllability as you go. Framework assumptions are the second axis: each framework gives you protections for free (parameterized queries, output encoding, CSRF tokens), and the findings live where teams bypass them - raw query methods, raw HTML insertion calls, disabled CSRF decorators. Grep for the bypass idioms specifically; they are a small, high-yield set.

## Time-boxing and

pairing with dynamic testing Time-box per area and track it visibly: authentication gets its fixed slice, then upload, then injection surfaces, and when the slice ends you report status and move. Without the box, one interesting subsystem eats the engagement. Pair everything with dynamic testing - a suspicious code path is not a finding until a live request confirms it, and conversely dynamic anomalies I cannot explain get a code review session. The pairing is what keeps false positives near zero and what lets me cite file and line in the report, which is the difference between a finding a developer fixes in an hour and one that gets debated for a sprint.

## Reporting Link every finding

to code location, the request that proves it, and the OWASP Top 10 2021 category for consistency with the rest of the assessment. State coverage explicitly: which areas were reviewed to what depth, and which were not touched. Clients respect a review that says "the billing module was not reviewed" far more than one that implies completeness it cannot back. Findings order by demonstrated impact, not by bug class fashion.

Scope and authorization. Code review requires repository access agreed in writing, and any dynamic confirmation runs only against environments the engagement covers. Source code and findings from the review are confidential to the engagement.