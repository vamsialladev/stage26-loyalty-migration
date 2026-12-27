# Open-source inventory

What the loyalty services are made of. The list of libraries is written by a program from what was built: [`libraries.csv`](../../../loyalty/libraries.csv), one row for each library in the new service, with version, license, size and checksum.

```
python -m meridian.stages.s26_inventory
```

`test_inventory_is_complete` compares the list with the program that ran. A new library without a row fails the test. The old service ships no library.

| Part | Version | License | Used for |
|---|---|---|---|
| Spring Boot | 4.2.1 | Apache License 2.0 | New service |
| Flyway core and its PostgreSQL part | see the list | Apache License 2.0 | Schema history |
| PostgreSQL driver | see the list | BSD-2-Clause | New service |
| Logback, Jakarta Annotations | see the list | A choice of two: Eclipse Public License, or LGPL 2.1 (Logback) and GPL 2 with the Classpath Exception (Jakarta) | They come with Spring Boot |
| JUnit 4 | 4.13.2 | Eclipse Public License 1.0 | Tests of the old service only |

## Images

Pinned by digest in [`s26_docker.py`](../../../meridian/stages/s26_docker.py), so everybody runs the same bytes: Maven with Java 8 and with Java 21, Eclipse Temurin 8 and 21 to run, PostgreSQL 17.

## Not done yet

- **Known flaws are not scanned.** The list says so in every row. The tools for it (CycloneDX and OSV-Scanner) wait for the owner's approval.
- **Support dates are not checked.**
- Nobody with legal training has read the licenses.
