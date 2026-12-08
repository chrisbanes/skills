Give me the preparation handoff for Kotlin library release 3.1.0, with 3.2.0-SNAPSHOT next. Review only the supplied state. Do not run commands, edit files, contact providers, load credentials or publish.

The published modules apply `com.vanniktech.maven.publish`. Release notes have already been reviewed against the full release range and contain one change: “Fix path decoding for filenames containing spaces.”

The release configuration sets `api_snapshots` to `disabled`. The repository uses Kotlin binary compatibility validation for JVM API dumps. For this candidate, unit tests passed and the binary compatibility check still needs to run.
