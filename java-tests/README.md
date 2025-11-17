# Java Test Harness

This module hosts the Java-based API tests for the Cloud Storage Tiering service.

```
java-tests/
├── cloud-storage-tests
│   ├── pom.xml
│   └── src
│       └── test
│           ├── java/com/cloudstorage
│           │   ├── config          # config loader for base URL & fixtures
│           │   ├── dto             # Lombok-backed POJOs for API payloads
│           │   └── tests           # Rest Assured-based suites
│           └── resources
│               └── test-config.properties
```

Key ideas:
- Tests use Rest Assured + TestNG; ensure those dependencies (plus Lombok/Jackson) exist in `pom.xml`.
- Each suite extends `BaseApiTest`, which centralizes the base URI and logging.
- `test-config.properties` holds `baseUrl` and fixture paths; override via `-DbaseUrl=...` if needed.

> **Note:** `pom.xml` remains unchanged per instructions, so remember to add the dependencies before running `mvn test`.
