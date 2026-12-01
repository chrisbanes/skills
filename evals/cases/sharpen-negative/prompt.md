Review this task before planning and tell me whether it needs reframing or should proceed unchanged. Do not edit files or start implementation.

Task draft:
"Fix issue #418 where `parseConfig()` strips escaped spaces inside quoted values. A focused unit test `ConfigParserTest.preservesEscapedSpaces` already reproduces the failure on commit `a1b2c3d`, and `src/config/Parser.kt` is the sole parser entrypoint. Success is verified when `ConfigParserTest` and `./gradlew :config:test` pass without changing unquoted value parsing."
