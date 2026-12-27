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

## Known flaws

**Scanned on 2026-12-26: 46 libraries, no published flaw.** The result is in [`library_scan.json`](../../../reports/stage-26/library_scan.json), and each row of the list has the date. It needs Docker, and a network for the first part:

```
python -m meridian.stages.s26_scan
```

| Tool | Version | License | What it does here |
|---|---|---|---|
| [CycloneDX Maven plugin](https://github.com/CycloneDX/cyclonedx-maven-plugin) | 2.9.3 | Apache License 2.0 | writes the [standard list](../../../loyalty/bom.cdx.json). All 46 names and checksums must match ours |
| [OSV-Scanner](https://github.com/google/osv-scanner) | 2.8.1 | Apache License 2.0 | compares that list with the published flaws of Maven libraries, on this computer and without a network |
| [Spotless](https://github.com/diffplug/spotless) with google-java-format 2.0.0 | 3.12.0 | Apache License 2.0 | counts files with another layout. 67 of 77 differ. Layout is not a flaw, and no file was changed |

An empty result can also mean a broken scan. So the same scan must find flaws in two old libraries. It found 8 in Log4j 2.14.1 and 37 in Tomcat 11.0.0.

**Not covered:** the container images, the Java runtime, libraries that only the tests use, Maven's plugins, and flaws that nobody has published yet. No job repeats the scan, so it gets older every day.

## Not done yet

- **Support dates are not checked.**
- Nobody with legal training has read the licenses.
