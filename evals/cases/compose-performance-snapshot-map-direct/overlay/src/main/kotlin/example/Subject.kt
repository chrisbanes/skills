package example

import androidx.compose.material.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.runtime.snapshots.SnapshotStateMap

@Composable
fun LiveLabels(defaults: Map<String, String>, liveOverrides: SnapshotStateMap<String, String>) {
  val labels = remember(defaults, liveOverrides) { defaults + liveOverrides }
  Text(labels.values.joinToString())
}

@Composable
fun StaticLabels(defaults: Map<String, String>, overrides: Map<String, String>) {
  val labels = remember(defaults, overrides) { defaults + overrides }
  Text(labels.values.joinToString())
}
