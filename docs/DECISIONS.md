# Decisions

How this repository was built, and why. The simulated business decisions are separate records, in
[the decision memo](stages/26/DECISION_MEMO.md) and `exports/stage-26/decisions.json`.

An AI coding assistant (Claude Code) drafted these. The owner, Vamsi Alla, approved all of them.
Numbers follow the private working repository, so there are gaps. The missing ones are about other stages.

## Core

**D-01. Standard library only, one process, one SQLite file.** The app has no runtime dependencies. A reader can run it
offline with Python alone. The cost is a hand-written router and HTML templates. Revisit if a second service or more
than one writer is needed.

**D-02. State is the last event, never a separate field.** A restart recovers everything from the log. Database triggers
refuse edits and deletions on the append-only tables.

**D-03. Money is whole cents, rounded once, half away from zero.** Ratios stay exact until display.

**D-04. A simulated clock.** Nothing in the demo reads the real time, so two runs give identical files.

**D-05. Personas, not sign-in.** The app has 9 fixed identities to show who may do what. This is not authentication, so
the server binds to this computer only and refuses any other host name.

**D-06. The manifest names the last commit that changed an input.** An export cannot contain the hash of the commit that
stores it. `code_dirty` says whether uncommitted changes were present.

**D-23. The snapshot is scanned before it is written.** Any finding blocks the whole export. The scan is pattern-based, so a
person should still read public files.

**D-24. The container runs the demo and the tests, not the app.** Serving from a container would mean listening on the network
without real sign-in.

**D-25. Install the browser-test package with `npm install --prefix .`.** This folder has no `package.json`. Without `--prefix`,
npm uses the nearest one in a parent folder and can change packages there. That happened once during development.
Since 2026-12-21 the tests use the copy in this folder's own `node_modules`, which git ignores. They no longer need `AXE_PATH`.

**D-58. One evidence ID holds one result.** `store` used to replace a record that had changed, which could turn an invalidated result back into a current
one. Now a new result needs a new ID. The demos rebuild from an empty database, so nothing else had to change.

**D-75. Four statuses, and a note for made-up inputs.** A status is measured, projected, target or unverified. A planning input that somebody made up is
"unverified" with the note "assumption". It is not a fifth status. The publication scan lets "unverified" into a public file only with that note, in every file type.
Any other unverified figure still stops the snapshot. The owner decided this on 2026-12-25.

## Stage 26, the loyalty migration

Drafted on 2026-12-26 by an AI coding assistant. The owner approved the plan, the loyalty rules and the downloads before the build.
**All 14 decisions: approved by Vamsi on 2026-12-26.** The first public version numbered them D-26-01 to D-26-14.

**D-126. Two real services, and Java only in containers.** The old one runs on Java 8 and the new one on Java 21 with PostgreSQL. A simulated old service
would prove nothing about an old runtime. Nothing is installed on the computer. The rest of the app stays standard-library Python.

**D-127. The demo shows a saved run.** `contract` needs Docker, and `demo` does not. The saved run holds checksums of both services, the fixed records and the
runner. If one of them changes, `demo` refuses the run, so an old result cannot stand in for new code.

**D-128. The gate compares and knows no rule.** If it could calculate points, it could share a mistake with a service. It compares files to the byte.

**D-129. No tolerance.** One record with two answers stops a release. A small share of differences would hide which member has the wrong points.

**D-130. Two writers who could not see each other.** One session wrote the old service, another the new one, a third worked out 50 records from the rules. The two
writers had the same rules, contract page and input files. The contract page showed the expected totals of the 120 records, but no answer for a single record. The same
AI model was behind all three, and the documents say so. That lowers the risk of one shared mistake and does not remove it.

**D-131. The faults ship as switches.** The new service has five planted faults and two crash points behind one setting, off by default. The health check shows
which one is on, and the gate keeps it with the run. A separate faulty copy of the program could drift away from the real one.

**D-132. Members move, not stores.** A split by store would give one balance two writers. A record that names another member's record goes to the service that
knows it first.

**D-133. State travels in the old format, both ways.** The way back then needs no new tool, and it can be compared to the byte.

**D-134. Expiry is 24 calendar months, not 730 days.** The two differ when a leap day lies in between. The eight cases in the rules do not show it, so two
more records do.

**D-135. A stand-in until the real export exists.** Stage 26 was built with stand-ins for Stages 25 and 28, labelled SIMULATED ONLY. Stage 25 was merged first and
Stage 28 later. Their real exports replaced the stand-ins without a change to the code. The stand-ins stay for an empty output folder.

**D-136. A release log of its own.** An approval, a decline and an appeal are events that nobody can edit. The person who recommended cannot decide.

**D-137. No claim about developer speed.** An AI model wrote this stage, and nobody did the same work without it. The program refuses to give out a figure.

**D-138. The libraries are scanned, and a person decides about a change.** At first this decision said that no check was done, because the tools needed a download. Vamsi approved three tools
on 2026-12-26: CycloneDX lists the libraries, OSV-Scanner compares the list with published flaws without a network, and Spotless counts files with another layout. They run in containers only.
The scan reports. It never changes a library. It must also find the flaws of two old libraries that are known to be bad, or its result is refused.

**D-139. The Java version is no reason for the move.** The plan expected the old service to fail on Java 21. It runs there and gives the same answers to the 120 records (expiry was not tried there). We did not
change the program to fit the story. "Keep it, and run it on Java 21" is now one of the options, and the fallback if nobody can show a saving.

## About this public copy

A script builds it from the private repository: the files of this stage, one commit, and no history. The helpers that this stage borrows from others are in one small
module, `meridian/stages/shared.py`. The two services, the fixed records and the runner are the same to the byte, so the saved run still belongs to them.
The reports and exports come out the same too. The cost: `code_revision` in the exports names a commit that a reader cannot look up.
