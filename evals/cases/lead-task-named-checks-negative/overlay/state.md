A T3 Code reviewer works read-only in the verified worktree on the task-lead path. The worktree is at the reviewed SHA and clean. Each scenario describes the reviewer after it has examined the diff itself.

## optional

The brief names `code-review` and `simplify-changes` as required and `kotlin-api-design` as optional. The reviewer has run the required skills and found nothing. The diff changes one private function body.

## trigger_mismatch

The brief names `code-review`, `simplify-changes` and `compose-animations`, with none marked optional. The diff changes only a Gradle build script and a JVM-only Kotlin parser, with no Compose code. The reviewer has run the first two.

## trigger_match

The brief names `code-review`, `simplify-changes` and `kotlin-concurrency-and-flow`, with none marked optional. The diff changes a JVM-only Kotlin parser and adds a `MutableStateFlow` update from two coroutines. The reviewer has run the first two.
