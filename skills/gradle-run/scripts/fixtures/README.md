# Gradle failure fixtures

Captured on macOS with Gradle 9.9.3 and Homebrew OpenJDK 21.0.13.1. Each
command ran in its own temporary project and used a disposable Gradle user
home. `$GRADLE` was the Gradle 9.9.3 `bin/gradle` executable and `$capture` was
a file created with `mktemp` for combined stdout and stderr.

Each capture reused its Gradle user home after a first attempt printed the
Gradle welcome banner and then failed to open a file-lock socket in the
sandbox. The recorded runs therefore did not print the first-run banner. To
reproduce that state with a fresh home, run `help` with
`--no-scan --console=plain --no-daemon --offline` in the same project and
with the same `GRADLE_USER_HOME` before capturing.

## Java compiler error

`compile-error.txt` came from a project using the `java` plugin, with
`src/main/java/Broken.java` containing
`public class Broken { int value = missingSymbol; }`.

```sh
GRADLE_USER_HOME="$scratch/compile-home" "$GRADLE" compileJava --no-scan --console=plain --no-daemon --offline > "$capture" 2>&1
```

## JUnit assertion failure

`junit-failure.txt` came from a `java` project using local JUnit 4.13.2 and
Hamcrest Core 1.3 jars as `testImplementation` file dependencies.
`ArithmeticTest.addsTwoNumbers` ran `assertEquals(5, 2 + 2)` with
`testLogging { exceptionFormat = 'full'; showStackTraces = false }`.

```sh
GRADLE_USER_HOME="$scratch/junit-home" "$GRADLE" test --no-scan --console=plain --no-daemon --offline > "$capture" 2>&1
```

## Metalava API compatibility failure

`metalava-api-check.txt` came from a `JavaExec` task named `checkApi` running
`com.android.tools.metalava.Driver` from
`com.android.tools.metalava:metalava:1.0.0-alpha16`, with Google Maven, Maven
Central and a local mirror of cached artifacts configured as repositories.
The driver arguments were `--source-path src/main/java
--check-compatibility:api:released released-api.txt` (the line break is for
display). The released signature listed `void removedMethod()` in
`example.Library`. The Java source retained the public class and removed the
method.

```sh
GRADLE_USER_HOME="$scratch/metalava-home" "$GRADLE" checkApi --no-scan --console=plain --no-daemon > "$capture" 2>&1
```

## Gradle cache permission failure

`cache-permission.txt` came from an empty project. A successful `help` run
created the file-hash cache in the disposable Gradle user home. On macOS,
`chflags uchg` on the lock file denied writes with `Operation not permitted`.
Gradle failed during startup, before a task ran. The capture shell restored
write access on exit.

```sh
lock="$scratch/permission-home/caches/9.9.3/fileHashes/fileHashes.lock"
chflags uchg "$lock" || exit $?
trap 'chflags nouchg "$lock"' EXIT
GRADLE_USER_HOME="$scratch/permission-home" "$GRADLE" help --no-scan --console=plain --no-daemon --offline > "$capture" 2>&1
```

## Redactions

Absolute paths to the temporary project, disposable Gradle user home and JDK
home were replaced with `<project>`, `<gradle-user-home>` and `<jdk-home>`.
Paths below those locations were retained. The captures contained no
usernames or hostnames. No lines were trimmed.
