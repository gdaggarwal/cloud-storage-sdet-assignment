# Cloud Storage API Test Guide (Java + TestNG)

This document assumes ~1 year experience with Java, Rest Assured, and basic DevOps tooling. Follow the steps in order to run the API tests locally, via Maven, or inside Jenkins.

---

## 1. Project Layout

```
cloud-storage-sdet-assignment-Lucidity/
├── cloud-storage-sdet-assignment/        # Python FastAPI service
└── java-tests/
    ├── test-fixtures/                    # Sample files for uploads
    ├── CLOUD_STORAGE_TEST_GUIDE.md       # This guide
    ├── README.md                         # Short module summary
    └── cloud-storage-tests/
        ├── pom.xml                       # Maven config (TestNG wired)
        ├── testng.xml                    # TestNG suite definition
        └── src/test/java/com/cloudstorage
            ├── config/TestConfig.java    # Loads baseUrl + sample file path
            ├── dto/*.java                # Lombok POJOs for API payloads
            └── tests/*.java              # Rest Assured + TestNG suites
```

---

## 2. Prerequisites

1. **Java 17+**
   ```bash
   java -version
   ```
2. **Maven 3.9+**
   ```bash
   mvn -v
   ```
3. **Python service running**
   ```bash
   cd cloud-storage-sdet-assignment
   source venv/bin/activate        # or use your Python environment
   uvicorn src.storage_service:app --host 0.0.0.0 --port 8988 --reload
   ```
4. **Sample upload file (>=1 MB)**
   ```bash
   mkdir -p java-tests/test-fixtures
   dd if=/dev/zero of=java-tests/test-fixtures/sample-5mb.bin bs=1m count=5
   ```

---

## 3. Configure Test Inputs

File: `java-tests/cloud-storage-tests/src/test/resources/test-config.properties`

```properties
baseUrl=http://127.0.0.1:8988
sampleFile=../test-fixtures/sample-5mb.bin
```

Override at runtime if needed:

- **System property**: `-DbaseUrl=http://localhost:9000`
- **TestNG run configuration** (IntelliJ): add VM option `-DsampleFile=/path/file.bin`

---

## 4. Run Tests in IntelliJ (Right-click)

1. Import the Maven project `java-tests/cloud-storage-tests/pom.xml`.
2. Ensure Lombok plugin is enabled (Settings ▸ Plugins ▸ Lombok).
3. Right-click any test class/method, e.g. `com.cloudstorage.tests.FileWorkflowTest`, choose **Run 'FileWorkflowTest'**.
4. IntelliJ uses the TestNG runner automatically; make sure the FastAPI service is still running and the sample file exists.

---

## 5. Run Tests via Maven + TestNG Suite

1. Open a terminal at `java-tests/cloud-storage-tests`.
2. Execute:
   ```bash
   mvn clean test
   ```
3. Maven uses `testng.xml` (already mapped in the `maven-surefire-plugin`), which runs:
   - `FileWorkflowTest`
   - `FileNegativeTest`
   - `AdminApiTest`
4. Reports appear in `target/surefire-reports/` (TestNG XML + plain text output).

To run a single class with Maven:

```bash
mvn -Dtest=FileWorkflowTest test
```

---

## 6. Jenkins Integration (Basic Pipeline)

1. **Create Jenkins job**
   - Type: Pipeline (recommended) or Freestyle.
2. **Workspace setup**
   - Ensure the repository (Python + Java tests) is checked out.
   - Install Java & Maven on the Jenkins agent.
3. **Pipeline snippet**

```groovy
pipeline {
  agent any
  environment {
    BASE_URL = 'http://127.0.0.1:8988'
  }
  stages {
    stage('Start Service') {
      steps {
        sh '''
          cd cloud-storage-sdet-assignment
          python3 -m venv venv
          . venv/bin/activate
          nohup uvicorn src.storage_service:app --host 0.0.0.0 --port 8988 &
          echo $! > ../uvicorn.pid
          sleep 3
        '''
      }
    }
    stage('API Tests') {
      steps {
        sh '''
          cd java-tests/cloud-storage-tests
          mvn clean test -DbaseUrl=$BASE_URL
        '''
      }
      post {
        always {
          junit 'target/surefire-reports/*.xml'
        }
      }
    }
  }
  post {
    always {
      sh '''
        if [ -f uvicorn.pid ]; then
          kill $(cat uvicorn.pid) || true
        fi
      '''
    }
  }
}
```

**Notes**
- For Freestyle jobs, add `Execute shell` steps that mirror the commands above.
- Always kill the FastAPI process at the end to keep the Jenkins agent clean.
- Use Jenkins credentials/parameters if you need to point `baseUrl` to a remote environment.

---

## 7. Troubleshooting Checklist

| Symptom | Likely Cause | Fix |
| --- | --- | --- |
| `Connection refused` | FastAPI service not running or wrong `baseUrl` | Start `uvicorn` on the same port or update `baseUrl` |
| `File size must be at least 1MB` | Sample file too small | Re-create sample file with `dd` command above |
| `test-config.properties` ignored | IntelliJ not loading resources | Mark `src/test/resources` as *Test Resources* folder, or pass `-DbaseUrl` |
| Multipart error | Missing `ContentType.MULTIPART` on file uploads | (Already set in `FileWorkflowTest`, but ensure any new upload tests do the same) |
| Jenkins build hangs | Uvicorn not stopped | Use PID file cleanup as shown in the pipeline example |

---

## 8. Summary Commands

```bash
# 1) Start API (from repo root)
cd cloud-storage-sdet-assignment
uvicorn src.storage_service:app --host 0.0.0.0 --port 8988 --reload

# 2) Run Java tests (separate terminal)
cd java-tests/cloud-storage-tests
mvn clean test

# 3) Run single test in IntelliJ
#   - Right-click FileWorkflowTest → Run
```

Once these steps work locally, plug the same commands into Jenkins to automate the regression suite. Feel free to add more TestNG classes—just drop them under `com.cloudstorage.tests` and register them in `testng.xml`.***
