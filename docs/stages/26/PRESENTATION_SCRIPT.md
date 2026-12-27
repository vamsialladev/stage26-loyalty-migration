# Presentation script: five minutes

A script, not a recording. Fictional company, synthetic data. Figures come from `reports/stage-26/`.

**0:00, the problem.** A store chain keeps its loyalty points in an old Java 8 batch job. A new Java 21 service should take over. If one rule differs, some members have the wrong points, and nobody notices.

**0:40, the usual check is not enough.** *(Open Releases, REL-260002.)* This version rounds half a point up. The old one rounds to the even number. Each service agrees with its own totals. Yet 14 of 120 records have two answers.

**1:30, the gate.** It gives both services the same records and compares every answer. It knows no points rule, so it cannot repeat a mistake in the points. One difference stops the release. It names the record, the member and both answers.

**2:10, a person decides.** *(Open REL-260008.)* The Head of Platform recommends. The CTO approves. The server refuses the same person twice, and the loyalty owner can appeal.

**2:50, what happens on a bad day.** *(Open Proof.)* The service crashes in the middle of a batch, two senders post the same file, a database change fails halfway. Points post once. Two members were moved and moved back, and the balances matched to the byte.

**3:30, the honest part.** *(Open Waves and cost.)* The move takes 90 engineer-weeks. It must save $109,615 a year to pay back in three years. Nobody has shown that saving. So I ask for the first wave only.

**4:10, what this does not show.** An AI model wrote both services from the same two pages, so they could share a mistake. It ran on one computer with 12 made-up members. I make no claim about developer speed.

**4:40, the decision.** Two waves, no tolerance for differences, and the old service stays until six conditions are met.

## Questions to expect

| Question | Short answer |
|---|---|
| Why not one cutover? | There is no small way back from it |
| Why no tolerance at all? | Each difference is a member with the wrong points |
| Why does the saved run count? | It is tied to checksums of the code. If the code changes, the app refuses it |
| Did AI make you faster? | Not known. Nobody did the same work without it |
