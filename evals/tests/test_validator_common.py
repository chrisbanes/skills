from evals.validators._common import mask_kotlin_comments
from evals.validators.compose_case import _has_test_call, _kotlin_code


def test_compose_ignores_calls_inside_nested_kotlin_comments():
    call = {"name": "animate", "arguments": {"value": "target"}}
    source = """
        @Test fun checksAnimation() {
            /* setup
                /* an inner comment */
                animate(value = target)
            */
        }
    """

    assert not _has_test_call(_kotlin_code(source), call)
    source += "\n@Test fun callsAnimation() { animate(value = target) }\n"
    assert _has_test_call(_kotlin_code(source), call)


def test_compose_masks_comments_after_an_apostrophe_in_a_backtick_test_name():
    call = {"name": "onNodeWithText", "arguments": {}}
    source = """
        @Test fun `doesn't recompose`() {
            // composeTestRule.onNodeWithText("x").assertIsDisplayed()
        }
    """

    assert not _has_test_call(_kotlin_code(source), call)
    assert _has_test_call(_kotlin_code(source.replace("// ", "")), call)


def test_kotlin_mask_preserves_character_literals_and_stops_at_bare_apostrophes():
    code = r"val chars = listOf('\'', '/', '\u0027')"
    source = f"{code} // comment\n' // comment\n"

    assert mask_kotlin_comments(source, compact=True) == f"{code} \n' \n"
