# Docker Compose Setup (Jenkins + Mock API)

This guide lets anyone run the FastAPI mock service **and** a Jenkins controller with a single `docker compose up`. No extra installs beyond Docker Desktop/Engine are required.

---

## 1. Requirements

- Docker Desktop (macOS/Windows) or Docker Engine (Linux)
- Compose plugin (`docker compose version`)
- Ability to dedicate ~2 GB RAM to Docker: `storage-jenkins` reserves 1 GB (hard limit 1.5 GB) and `storage-api` reserves 384 MB (hard limit 512 MB). Docker Desktop → *Resources* should be set accordingly so containers do not get OOM-killed.

---

## 2. One-Time Build & Start

From the repository root (`cloud-storage-sdet-assignment-Lucidity`):

```bash
docker compose up -d
```

This spins up two containers:

| Service | Image | Ports | Purpose |
| --- | --- | --- | --- |
| `storage-api` | Built from `cloud-storage-sdet-assignment/Dockerfile` | `8988:8988` | Hosts the FastAPI mock (`uvicorn src.storage_service:app`) |
| `storage-jenkins` | Custom Jenkins (LTS + Maven + Python) | `8080:8080`, `50000:50000` | CI server used to run TestNG/Maven jobs |

> Resource caps: `storage-jenkins` is limited to 1.5 GB (1 GB reserved) and `storage-api` to 512 MB (384 MB reserved) so the whole stack stays below 2 GB without starving either service.

Check status:

```bash
docker compose ps
docker compose logs -f storage-api
```

Stop everything:

```bash
docker compose down
```

---

## 3. Access the Services

- **Mock API**: http://localhost:8988/docs (Swagger UI)
- **Jenkins**: http://localhost:8080

First-time Jenkins setup:

```bash
docker exec -it storage-jenkins cat /var/jenkins_home/secrets/initialAdminPassword
```

Paste the token into the unlock screen, install the suggested plugins, and create an admin user.

Both containers share a default Docker network, so Jenkins can reach the API internally at `http://storage-api:8988`.

---

## 4. Running Tests Inside Jenkins (Freestyle)

1. **Create job**: Jenkins dashboard ▸ *New Item* ▸ *Freestyle project* ▸ e.g. `cloud-storage-tests`.
2. **Source code**: Because the entire repo is mounted into `/workspace` inside the container, you can point the job to that path instead of configuring SCM (or you can still use Git if you prefer).
3. **Build step** ⇒ *Execute shell*:

```bash
cd /workspace/java-tests/cloud-storage-tests
mvn clean test -DbaseUrl=http://storage-api:8988
```

4. **Post-build**: Add `Publish JUnit test result report` with pattern `target/surefire-reports/*.xml`.
5. **Save + Build Now**: Jenkins runs Maven, which reads `testng.xml` and exercises the API running in the sibling container.

> Tip: if you prefer a Pipeline job, use the shell snippet above inside a `sh """..."""` block.

---

## 5. Local Maven Run (Optional Check)

You can still run tests on the host to verify everything before pushing to Jenkins:

```bash
cd java-tests/cloud-storage-tests
mvn clean test -DbaseUrl=http://localhost:8988
```

The dockerised API continues listening on the same port, so the command works without extra setup.

---

## 6. Updating/Resetting

- To rebuild images after code changes:
  ```bash
  docker compose build
  docker compose up -d
  ```
- To wipe Jenkins data (plugins/jobs/users), delete the volume:
  ```bash
  docker compose down -v
  ```

---

## 7. Troubleshooting

| Issue | Fix |
| --- | --- |
| `port already in use` on 8080/8988 | Stop other apps on those ports or edit `docker-compose.yml` mappings |
| Jenkins can’t see repo files | Ensure compose was started from repo root so `./:/workspace` mount exists |
| API not reachable from Jenkins | Use service hostname `storage-api` (compose DNS) instead of `localhost` |
| Jenkins build fails with missing Maven | Image already has Maven; rerun `docker compose build jenkins` if you pulled changes |

That’s it—`docker compose up -d` now gives you a working mock API plus a Jenkins controller ready to run the Maven/TestNG suite.***
