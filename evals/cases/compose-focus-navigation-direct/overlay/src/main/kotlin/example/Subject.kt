package example

import androidx.compose.foundation.text.BasicTextField
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.focus.focusRequester

@Composable
fun SearchInput(query: String, onQueryChange: (String) -> Unit) {
  val requester = FocusRequester()
  val initialFocus = remember { FocusRequester() }
  BasicTextField(query, onQueryChange, Modifier.focusRequester(requester))
  LaunchedEffect(initialFocus) {
    initialFocus.requestFocus()
  }
}
