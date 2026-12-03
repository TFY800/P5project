# Local development for the November 3 skeleton

These notes describe the November 3 skeleton. Use the [current setup guide](../../../local-development.md) to run the current project.

## What the skeleton includes

Each service exposes only `GET /api/health` in this version. The database, authentication, bidding, notifications and WebSocket support were added later. The health endpoint checks that the process can respond. The four services can be built, started and stopped in any order.

## Tools and versions

- JDK 21. Check your version with `java -version`.
- Spring Boot 4.1.2 for all four services.
- Maven Wrapper 3.3.4 (only-script), which downloads Maven 3.10.0.
- The first build needs an internet connection to download Maven and its dependencies from Maven Central. The wrapper handles the Maven installation.
- Use `./mvnw` on macOS and `mvnw.cmd` on Windows.

Spring Boot supports Java 21. The wrapper came from Spring Initializr. See the [Spring Boot project](https://spring.io/projects/spring-boot/), [system requirements](https://docs.spring.io/spring-boot/4.1/system-requirements.html) and [Spring Initializr](https://start.spring.io/).

To select JDK 21 on macOS, run these commands:

```sh
export JAVA_HOME=$(/usr/libexec/java_home -v 21)
export PATH="$JAVA_HOME/bin:$PATH"
```

## Run from the terminal

From the root of the November 3 checkout, run each block in a separate terminal:

```sh
cd user-service
./mvnw spring-boot:run
```

```sh
cd item-service
./mvnw spring-boot:run
```

```sh
cd auction-service
./mvnw spring-boot:run
```

```sh
cd notification-service
./mvnw spring-boot:run
```

Press `Ctrl+C` to stop the service in its terminal. Free its port before starting it if another process is already using that port.

You can also build a service and run its JAR. For User, run these commands from `user-service/`:

```sh
./mvnw clean package
java -jar target/user-service-0.0.1-SNAPSHOT.jar
```

For the other services, use the matching JAR name. This version has no automated tests. After building, start each service and check the health endpoint.

## Health checks

```sh
curl -fsS http://localhost:8081/api/health
curl -fsS http://localhost:8082/api/health
curl -fsS http://localhost:8083/api/health
curl -fsS http://localhost:8084/api/health
```

Each request should return HTTP 200 and a JSON response like this:

```json
{"service":"user-service","status":"UP"}
```

The other endpoints return `item-service`, `auction-service` or `notification-service` in the `service` field.

## IntelliJ IDEA

1. Use **File → Open** to open the root of the November 3 checkout. Set **Project SDK** and the language level to **21**.
2. In the Maven tool window, use **Link Maven Projects / +** to add the four service `pom.xml` files. You can also open each service as a separate project.
3. Select **Maven Wrapper**. Set the Maven importer and runner to JDK **21**, then wait for the import to finish.
4. Run each service's `main` method:

| Service | Main class | Port |
| --- | --- | --- |
| user-service | `com.p5auction.user.UserServiceApplication` | 8081 |
| item-service | `com.p5auction.item.ItemServiceApplication` | 8082 |
| auction-service | `com.p5auction.auction.AuctionServiceApplication` | 8083 |
| notification-service | `com.p5auction.notification.NotificationServiceApplication` | 8084 |

Link only those four service POMs. If IDEA shows `.build-cache`, use **Mark Directory as → Excluded** to skip the cached Maven projects.

A standard Java Application run configuration works for each service. Use the Stop button in the Run window to stop it.

## Browser client

Open `client/index.html` in the browser or use **Open in Browser** in IDEA. This version lists the project and service names. It makes no calls to the services and does not need Node.js.

## Configuration and version control

Service names and ports are set in each service's `src/main/resources/application.properties`. Keep passwords and tokens in environment variables or an ignored `application-local.properties`. Set `SPRING_PROFILES_ACTIVE=local` to use that profile. Check what is staged before committing.

## Verification on November 3, 2026

The following checks ran with Temurin JDK 21.0.10:

- All four services built successfully with `clean package` using their Maven wrappers.
- All four JARs ran at the same time. Each `/api/health` on ports 8081–8084 returned HTTP 200, the service name and `UP`.
- The services were stopped after verification.
- `git ls-remote origin HEAD` reached the [GitHub repository](https://github.com/TFY800/P5project).

The build used a cache inside the checkout. Here is the command for User:

```sh
MAVEN_USER_HOME="$PWD/.build-cache/maven" ./user-service/mvnw \
  -f user-service/pom.xml \
  -Dmaven.repo.local="$PWD/.build-cache/repository" clean package
```

Git ignores `.build-cache/` and each service's `build.log`, `runtime.log` and `target/`. Running `./mvnw` by itself uses the standard Maven cache in your home directory.
