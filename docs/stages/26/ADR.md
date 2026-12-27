# Architecture decision record: move the loyalty service in waves

Fictional company, synthetic data, simulated roles. **Status:** proposed. **Recommends:** Head of Platform. **Decides:** CTO. The full record is DEC-260001 in [`decisions.json`](../../../exports/stage-26/decisions.json).

**Context.** The old service was built for Java 8 and keeps its state in one file. It also runs on Java 21, with the same answers to the 120 records (expiry was not tried there), so the Java version alone is no reason to replace it. The program has 12 made-up members here. A real one would have many, and each wrong balance is a person with the wrong points.

| Option | For | Against | Result |
|---|---|---|---|
| Keep the old service, and run it on Java 21 | No change to the program in the test, and the same answers to the 120 records. The effort of a real move is not measured yet | One sender at a time. Its file keeps no batch, order or reject reason, and no database enforces the rules | The fallback, if no yearly saving can be shown |
| Rewrite and switch in one night | Two systems for the shortest time | One mistake reaches everybody. No small way back | Not recommended |
| **Move in waves, by member** | Small way back, one writer for each balance | Two services to run for a while | **Recommended** |
| Buy a points ledger | Less code to own | The rules must still be proven equal | Not assessed. No product or price was checked |

**Decision asked for.** Run the new service beside the old one, prove the same answers, then move members in two waves.

| Technical choice | Reason |
|---|---|
| Java 21 and Spring Boot | Required by the brief of this stage |
| PostgreSQL for the ledger | Safety with two senders must be tested on a real server |
| Rules in plain Java | They can be tested without Spring and without a database |
| One transaction for each batch | A batch posts completely or not at all |
| One batch at a time | Simple and safe. It limits throughput |
| Expiry entries in the ledger, with their month | One entry for each member and month, enforced by the database. The earlier release still adds up the right balance |
| State exchanged in the old format | The way back needs no new tool |

**Consequences.** Two services run until retirement. The file format and the reject codes stay fixed until then.

**What would change this.** Parity cannot be reached. The directory team offers a REST service. A hiring freeze stops the work after wave 1.

**Dissent (simulated).** The loyalty business owner wants one cutover, so that support staff learn one system. The answer: staff see the same reject codes in both services, and one cutover has no small way back.

**Next review:** 2027-04-07 (simulated), or after wave 1.
